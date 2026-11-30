"""Group 3 pipeline: locality analysis + FCFS/SSTF/LOOK simulation.

Usage:
    python run_all.py data/hm_0_sample1000.csv data/rsrch_0_sample1000.csv
    python run_all.py path/to/hm_0.csv.gz --max-rows 200000
Outputs go to results/ (figures/*.png, results.json, results.md).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from trace_io import load_trace  # noqa: E402
from locality import (MIB, block_reuse, classify, jump_distance, pattern_summary,  # noqa: E402
                      region_concentration, top_share)
from schedulers import fixed_batches, overlap_batches, simulate  # noqa: E402
from cross_group_analysis import run_cross_group_analysis  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "results")
FIG = os.path.join(OUT, "figures")
QUEUE_DEPTHS = [4, 8, 16, 32, 64]
MAIN_Q = 16
N_SHUFFLE = 5
COL = {"Read": "#2864A3", "Write": "#D97732",
       "FCFS": "#7a7a7a", "SSTF": "#2864A3", "LOOK": "#3a9a5b"}
CLS_COL = {"sequential": "#3a9a5b", "near-sequential": "#9fcf8f", "random": "#c9c9c9"}

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "axes.titleweight": "bold",
})


def name_of(path):
    base = os.path.basename(path)
    return base.split("_sample")[0].replace(".gz", "").replace(".zip", "").replace(".csv", "")


def analyse(path, max_rows, origin=None):
    df = load_trace(path, max_rows, origin)
    vol = name_of(path).replace("_cleaned", "")
    res = {
        "volume": vol, "file": os.path.basename(path), "format": df.attrs["format"],
        "n_requests": len(df), "n_dropped": df.attrs["n_dropped"],
        "duration_sec": float(df["t_sec"].iloc[-1]),
        "read_share": float((df["Type"] == "Read").mean()),
        "n_reads": int((df["Type"] == "Read").sum()),
        "offset_span_gib": float((df["end"].max() - df["Offset"].min()) / 2**30),
    }
    if "datetime" in df:
        res["start_utc"] = str(df["datetime"].iloc[0])
        res["end_utc"] = str(df["datetime"].iloc[-1])
    res["pattern"] = pattern_summary(df)
    curve = region_concentration(df)
    res["regions_touched_1mib"] = len(curve)
    res["top10pct_region_share"] = top_share(curve, 0.10)
    res["top1pct_region_share"] = top_share(curve, 0.01)
    res["distinct_offset_size_pairs"] = int(df.groupby(["Offset", "Size"]).ngroups)
    export_labels(df, vol)
    reuse = block_reuse(df)
    res["block_reuse_frac"] = reuse["reuse_frac"]
    res["footprint_mib"] = reuse["footprint_mib"]
    rd = reuse["reuse_distances"]
    res["median_reuse_distance"] = float(np.median(rd)) if len(rd) else None
    res["reuse_within_100_frac"] = float((rd <= 100).mean()) if len(rd) else None

    offs, sizes = df["Offset"].to_numpy(), df["Size"].to_numpy()
    t, lat = df["t_sec"].to_numpy(), df["latency_ms"].to_numpy()
    res["sched_by_q"], res["queue_stats"] = {}, {}
    for q in QUEUE_DEPTHS:
        b = overlap_batches(t, lat, q)
        lens = np.array([e - s for s, e in b])
        res["queue_stats"][q] = {
            "n_queues": int(len(b)),
            "share_req_in_shared_queue": float(lens[lens > 1].sum() / len(df)),
            "mean_queue_len_when_shared": float(lens[lens > 1].mean()) if (lens > 1).any() else 1.0,
            "median_queue_len_per_request": float(np.median(np.repeat(lens, lens))),
            "share_queues_at_cap": float((lens == q).mean()),
        }
        res["sched_by_q"][q] = simulate(offs, sizes, q, b)
    res["fixed_q16"] = simulate(offs, sizes, MAIN_Q, fixed_batches(len(df), MAIN_Q))

    # Does the access pattern matter? Same queue structure, addresses shuffled.
    b16 = overlap_batches(t, lat, MAIN_Q)
    rng = np.random.default_rng(42)
    shuf = {a: [] for a in ["FCFS", "SSTF", "LOOK"]}
    for _ in range(N_SHUFFLE):
        p = rng.permutation(len(offs))
        r = simulate(offs[p], sizes[p], MAIN_Q, b16)
        for a in shuf:
            shuf[a].append(r[a]["mean_distance_per_req"])
    res["shuffled_q16_mean"] = {a: float(np.mean(v)) for a, v in shuf.items()}
    return df, res, curve


def export_labels(df, vol):
    """Per-request labels for other groups, joined on row_id (row number in Group 1's file)."""
    import pandas as pd
    gaps = jump_distance(df)
    pattern = np.concatenate([["first"], classify(gaps)])
    gap_col = pd.array(np.concatenate([[0], gaps]), dtype="Int64")
    gap_col[0] = pd.NA
    seen = np.zeros(len(df), dtype=bool)
    last = set()
    for i, (o, e) in enumerate(zip(df["Offset"].to_numpy(), df["end"].to_numpy())):
        blocks = range(o // 4096, (e - 1) // 4096 + 1)
        seen[i] = any(b in last for b in blocks)
        last.update(blocks)
    region = df["Offset"] // MIB
    counts = region.value_counts()
    hot = set(counts.index[: max(int(np.ceil(0.1 * len(counts))), 1)])
    out = pd.DataFrame({
        "row_id": df["row_id"].to_numpy(), "Type": df["Type"].to_numpy(),
        "gap_bytes": gap_col, "pattern": pattern,
        "block_reused": seen, "hot_region_top10": region.isin(hot).to_numpy(),
    }).sort_values("row_id")
    out.to_csv(os.path.join(OUT, f"access_labels_{vol}.csv.gz"), index=False, compression="gzip")


def reduction(sim, alg):
    return 1 - sim[alg]["mean_distance_per_req"] / sim["FCFS"]["mean_distance_per_req"]


def plot_all(runs):
    n = len(runs)
    # F1 address-vs-time: whole trace + busiest minute
    for df, res, _ in runs:
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
        ax = axes[0]
        for tp in ["Read", "Write"]:
            s_ = df[df["Type"] == tp]
            ax.scatter(s_["t_sec"] / 3600, s_["offset_gib"], s=1, alpha=0.3, c=COL[tp],
                       label=tp, lw=0, rasterized=True)
        ax.set(title=f"{res['volume']}: whole trace", xlabel="Time since first request (hours)",
               ylabel="Logical offset (GiB)")
        ax.legend(frameon=False, markerscale=8)
        minute = (df["t_sec"] // 60).astype(int)
        busiest = int(minute.value_counts().idxmax())
        w = df[minute == busiest]
        ax = axes[1]
        for tp in ["Read", "Write"]:
            s_ = w[w["Type"] == tp]
            ax.scatter(s_["t_sec"] - busiest * 60, s_["offset_gib"], s=3, alpha=0.5, c=COL[tp],
                       label=tp, lw=0, rasterized=True)
        ax.set(title=f"Busiest minute ({len(w):,} requests)", xlabel="Seconds into that minute",
               ylabel="Logical offset (GiB)")
        res["busiest_minute"] = {"start_sec": busiest * 60, "n": int(len(w))}
        fig.savefig(os.path.join(FIG, "fig1_offset_vs_time.png")); plt.close(fig)

    # F2 jump-distance CDF
    fig, ax = plt.subplots(figsize=(6, 3.8))
    styles = ["-", "--", ":"]
    for i, (df, res, _) in enumerate(runs):
        g = np.abs(jump_distance(df)).astype(float)
        g_plot = np.sort(np.where(g == 0, 1, g))  # put zeros at 1 byte on log axis
        ax.plot(g_plot, np.arange(1, len(g) + 1) / len(g), styles[i % 3], color="#333",
                label=res["volume"])
    for x, lab in [(128 * 1024, "128 KiB"), (MIB, "1 MiB"), (2**30, "1 GiB")]:
        ax.axvline(x, color="#bbb", lw=0.8)
        ax.text(x, 0.03, lab, rotation=90, ha="right", fontsize=8, color="#777")
    ax.set_xscale("log")
    ax.set(title="Distance between consecutive requests (CDF)",
           xlabel="|start of next - end of previous| (bytes, 0 plotted at 1)",
           ylabel="Share of transitions")
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(os.path.join(FIG, "fig2_jump_distance_cdf.png")); plt.close(fig)

    # F3 pattern shares
    labels, rows = [], []
    for _, res, _ in runs:
        p = res["pattern"]
        for key, lab in [("all", "all"), ("Read_same_type", "reads only"),
                         ("Write_same_type", "writes only")]:
            if key in p:
                labels.append(f"{res['volume']}\n{lab}")
                rows.append(p[key])
    fig, ax = plt.subplots(figsize=(1.25 * len(labels) + 1.5, 3.8))
    bottom = np.zeros(len(rows))
    for k in ["sequential", "near-sequential", "random"]:
        v = np.array([r[k] for r in rows])
        ax.bar(labels, v, bottom=bottom, color=CLS_COL[k], label=k, width=0.65)
        for i, (b, x) in enumerate(zip(bottom, v)):
            if x > 0.06:
                ax.text(i, b + x / 2, f"{x:.0%}", ha="center", va="center", fontsize=8)
        bottom += v
    ax.set(title="Sequential vs random transitions", ylabel="Share of transitions",
           ylim=(0, 1))
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    fig.savefig(os.path.join(FIG, "fig3_pattern_shares.png")); plt.close(fig)

    # F4 hot regions
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    for i, (_, res, curve) in enumerate(runs):
        ax.plot(curve["region_frac"], curve["access_frac"], styles[i % 3], color="#333",
                label=f"{res['volume']} ({res['regions_touched_1mib']} regions)")
    ax.plot([0, 1], [0, 1], color="#ccc", lw=0.8, label="perfectly uniform")
    ax.set(title="Concentration of accesses (1 MiB regions)",
           xlabel="Hottest share of touched regions", ylabel="Share of requests")
    ax.legend(frameon=False)
    fig.savefig(os.path.join(FIG, "fig4_region_concentration.png")); plt.close(fig)

    # F5 mean distance vs queue depth
    fig, axes = plt.subplots(1, n, figsize=(5.2 * n, 3.6), squeeze=False)
    for ax, (_, res, _) in zip(axes[0], runs):
        for a in ["FCFS", "SSTF", "LOOK"]:
            y = [res["sched_by_q"][q][a]["mean_distance_per_req"] / 2**20 for q in QUEUE_DEPTHS]
            ax.plot(QUEUE_DEPTHS, y, "o-", color=COL[a], label=a)
        ax.set_xscale("log", base=2); ax.set_xticks(QUEUE_DEPTHS, [str(q) for q in QUEUE_DEPTHS])
        ax.set(title=f"{res['volume']}: movement per request",
               xlabel="Queue depth cap (overlapping requests the scheduler may reorder)",
               ylabel="Mean logical movement per request (MiB)", ylim=(0, None))
        ax.legend(frameon=False, loc="center right")
    fig.savefig(os.path.join(FIG, "fig5_sched_vs_queue_depth.png")); plt.close(fig)

    # F6 real vs shuffled (absolute movement)
    fig, axes = plt.subplots(1, n, figsize=(4.6 * n, 3.6), squeeze=False)
    algs = ["FCFS", "SSTF", "LOOK"]; x = np.arange(3); w = 0.38
    for ax, (_, r, _) in zip(axes[0], runs):
        real = [r["sched_by_q"][MAIN_Q][a]["mean_distance_per_req"] / 2**20 for a in algs]
        shuf = [r["shuffled_q16_mean"][a] / 2**20 for a in algs]
        top = max(real + shuf)
        b1 = ax.bar(x - w / 2, real, w, color=[COL[a] for a in algs], label="real arrival order")
        b2 = ax.bar(x + w / 2, shuf, w, color=[COL[a] for a in algs], alpha=0.35,
                    hatch="//", edgecolor="white", label="same requests, shuffled")
        for bars in (b1, b2):
            for bar in bars:
                ax.text(bar.get_x() + w / 2, bar.get_height() + top * 0.015,
                        f"{bar.get_height():.0f}", ha="center", fontsize=8)
        ax.set_xticks(x, algs)
        ax.set(title=f"{r['volume']}: real vs shuffled (Q={MAIN_Q})",
               ylabel="Mean logical movement per request (MiB)", ylim=(0, top * 1.12))
        ax.legend(frameon=False, fontsize=8)
    fig.savefig(os.path.join(FIG, "fig6_real_vs_shuffled.png")); plt.close(fig)


def write_tables(runs):
    L = ["# Group 3 results (auto-generated by run_all.py)\n"]
    L.append("## Dataset\n")
    L.append("| Volume | Requests | Dropped | Duration (s) | Read share | Address span (GiB) | Start (UTC) |")
    L.append("|---|---|---|---|---|---|---|")
    for _, r, _ in runs:
        L.append(f"| {r['volume']} | {r['n_requests']:,} | {r['n_dropped']} | "
                 f"{r['duration_sec']:.1f} | {r['read_share']:.1%} | {r['offset_span_gib']:.2f} | {r.get('start_utc','-')} |")
    L.append("\n## Locality\n")
    L.append("| Volume | Sequential | Near-seq (<=128 KiB) | Random | Median jump (MiB) | "
             "Mean seq. run | Top-10% regions' share | 4 KiB block reuse | Footprint (MiB) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for _, r, _ in runs:
        p = r["pattern"]["all"]
        L.append(f"| {r['volume']} | {p['sequential']:.1%} | {p['near-sequential']:.1%} | "
                 f"{p['random']:.1%} | {r['pattern']['median_abs_jump_mib']:.1f} | "
                 f"{r['pattern']['mean_seq_run']:.2f} | {r['top10pct_region_share']:.1%} | "
                 f"{r['block_reuse_frac']:.1%} | {r['footprint_mib']:.1f} |")
    L.append("\nSame-type view (consecutive reads only / writes only):\n")
    L.append("| Volume | Type | Sequential | Near-seq | Random |")
    L.append("|---|---|---|---|---|")
    for _, r, _ in runs:
        for t in ["Read", "Write"]:
            k = f"{t}_same_type"
            if k in r["pattern"]:
                p = r["pattern"][k]
                L.append(f"| {r['volume']} | {t} | {p['sequential']:.1%} | "
                         f"{p['near-sequential']:.1%} | {p['random']:.1%} |")
    L.append(f"\n## Scheduling simulation (queue depth {MAIN_Q})\n")
    L.append("| Volume | Algorithm | Mean movement / req (MiB) | Reduction vs FCFS | "
             "Max push-back | P95 push-back | Shuffled: movement / req (MiB) | "
             "Shuffled: reduction vs FCFS |")
    L.append("|---|---|---|---|---|---|---|---|")
    for _, r, _ in runs:
        sim, sh = r["sched_by_q"][MAIN_Q], r["shuffled_q16_mean"]
        for a in ["FCFS", "SSTF", "LOOK"]:
            red = reduction(sim, a)
            sred = 1 - sh[a] / sh["FCFS"]
            L.append(f"| {r['volume']} | {a} | {sim[a]['mean_distance_per_req'] / 2**20:.1f} | "
                     f"{red:.1%} | {sim[a]['max_pushback']} | {sim[a]['p95_pushback']:.0f} | "
                     f"{sh[a] / 2**20:.1f} | {sred:.1%} |")
    L.append("\n## Reduction vs FCFS by queue depth\n")
    L.append("| Volume | Algorithm | " + " | ".join(f"Q={q}" for q in QUEUE_DEPTHS) + " |")
    L.append("|---|---|" + "---|" * len(QUEUE_DEPTHS))
    for _, r, _ in runs:
        for a in ["SSTF", "LOOK"]:
            L.append(f"| {r['volume']} | {a} | " + " | ".join(
                f"{reduction(r['sched_by_q'][q], a):.1%}" for q in QUEUE_DEPTHS) + " |")
    L.append("\n## Queues formed from overlapping requests\n")
    L.append("| Volume | Cap Q | Queues | Requests in a queue of 2+ | Mean length of shared queues | Median queue length seen by a request | Queues that hit the cap |")
    L.append("|---|---|---|---|---|---|---|")
    for _, r, _ in runs:
        for q in QUEUE_DEPTHS:
            qs = r["queue_stats"][q]
            L.append(f"| {r['volume']} | {q} | {qs['n_queues']:,} | {qs['share_req_in_shared_queue']:.1%} | "
                     f"{qs['mean_queue_len_when_shared']:.2f} | {qs['median_queue_len_per_request']:.0f} | {qs['share_queues_at_cap']:.1%} |")
    L.append(f"\n## Sensitivity: fixed groups of {MAIN_Q} (ignores timing)\n")
    L.append("| Volume | Algorithm | Mean movement / req (MiB) | Reduction vs FCFS |")
    L.append("|---|---|---|---|")
    for _, r, _ in runs:
        f = r["fixed_q16"]
        for a in ["FCFS", "SSTF", "LOOK"]:
            L.append(f"| {r['volume']} | {a} | {f[a]['mean_distance_per_req'] / 2**20:.1f} | "
                     f"{1 - f[a]['mean_distance_per_req'] / f['FCFS']['mean_distance_per_req']:.1%} |")
    L.append("\n## Extra locality numbers\n")
    for _, r, _ in runs:
        L.append(f"- {r['volume']}: top 1% of regions hold {r['top1pct_region_share']:.1%} of requests; "
                 f"{r['reuse_within_100_frac']:.1%} of reuses happen within 100 requests; "
                 f"{r['distinct_offset_size_pairs']:,} distinct (Offset, Size) pairs; "
                 f"median reuse distance {r['median_reuse_distance']} requests; "
                 f"busiest minute starts at {r['busiest_minute']['start_sec']} s with {r['busiest_minute']['n']:,} requests")
    with open(os.path.join(OUT, "results.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--max-rows", type=int, default=None)
    ap.add_argument("--origin-filetime", type=int, default=None,
                    help="FILETIME of the first request (Group 1 README), to report UTC times")
    args = ap.parse_args()
    os.makedirs(FIG, exist_ok=True)
    runs = [analyse(p, args.max_rows, args.origin_filetime) for p in args.traces]
    plot_all(runs)
    write_tables(runs)
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as fh:
        json.dump([r for _, r, _ in runs], fh, indent=2, default=str)
    # Windows consoles often use a legacy code page (e.g. cp950); never crash on printing.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    with open(os.path.join(OUT, "results.md"), encoding="utf-8") as fh:
        print(fh.read())

    # Cross-group step: Group 3 access labels joined with response times (Fig 7, Fig 8).
    print("\n[Group 3] Running cross-group latency analysis...")
    run_cross_group_analysis(trace_path=args.traces[0], volume=runs[0][1]["volume"])


if __name__ == "__main__":
    main()
