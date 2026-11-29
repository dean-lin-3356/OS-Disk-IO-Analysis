#!/usr/bin/env python3
"""Group 2 - Response time analysis of the MSR Cambridge hm_1 trace.

Run from the repository root:
    python group2/latency_analysis.py
    python group2/latency_analysis.py --access-labels group3/results/<labels>.csv

Input: group1/hm_1_cleaned.zip (Group 1 cleaned data, 609,311 rows).
Units in the cleaned file: Timestamp = s from first request, Size = KiB,
Offset = bytes, ResponseTime = ms. row_id = row number in the cleaned file (from 0).

Output: group2/results/*.csv and group2/results/figures/fig*.png
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

DATA = Path("group1/hm_1_cleaned.zip")
OUT = Path("group2/results")
FIG = OUT / "figures"

OPS = ["Read", "Write"]
COLORS = {"Read": "#2f6db5", "Write": "#d9822b"}   # project-wide colours
GREY = "#8c8c8c"
DPI = 200
WINDOW_S = 60                                      # I/O intensity window
MIN_GROUP = 100                                    # min requests to plot / interpret a group

SIZE_EDGES = [0, 4, 8, 16, 32, 64, 128, np.inf]    # KiB, right-inclusive
SIZE_LABELS = ["<=4", "4-8", "8-16", "16-32", "32-64", "64-128", ">128"]
LAT_EDGES = [0, 0.1, 1, 10, 100, np.inf]           # ms, left-inclusive
LAT_LABELS = ["<0.1", "0.1-1", "1-10", "10-100", ">=100"]
ACCESS = ["First access", "Re-access"]


# ------------------------------------------------------------------ load
def load(path):
    df = pd.read_csv(path)
    df = df.rename(columns={"Timestamp": "time_s", "Type": "op", "Offset": "offset_bytes",
                            "Size": "size_kib", "ResponseTime": "latency_ms"})
    df.index.name = "row_id"
    bad = ~df.op.isin(OPS) | ~(df.latency_ms >= 0)
    if bad.any():
        raise SystemExit(f"{bad.sum()} invalid rows in {path}; expected Group 1 cleaned data")
    return df[["time_s", "op", "offset_bytes", "size_kib", "latency_ms"]]


# ------------------------------------------------------------------ helpers
def summarize(s):
    p50, p95, p99 = np.percentile(s, [50, 95, 99])
    return pd.Series({"count": len(s), "mean_ms": s.mean(), "std_ms": s.std(),
                      "min_ms": s.min(), "p50_ms": p50, "p95_ms": p95, "p99_ms": p99,
                      "max_ms": s.max()})


def spearman(a, b):
    pair = pd.DataFrame({"a": a, "b": b}).dropna()
    if len(pair) < 3 or pair.a.nunique() < 2 or pair.b.nunique() < 2:
        return np.nan
    r = pair.rank()
    return r.a.corr(r.b)


def by_op(df, value, extra=None):
    """summarize(value) for each op (and an optional extra grouping column)."""
    keys = ["op"] + ([extra] if extra else [])
    t = df.groupby(keys, observed=True)[value].apply(summarize).unstack()
    t["count"] = t["count"].astype(int)
    return t


# ------------------------------------------------------------------ analyses
def latency_stats(df):
    t = pd.concat([summarize(df.latency_ms).rename("All"),
                   *[summarize(g.latency_ms).rename(o) for o, g in df.groupby("op")]], axis=1).T
    t["count"] = t["count"].astype(int)
    t.insert(1, "share_pct", (t["count"] / len(df) * 100).round(1))
    return t.rename_axis("op")


def distribution(df):
    b = pd.cut(df.latency_ms, LAT_EDGES, labels=LAT_LABELS, right=False)
    t = (pd.crosstab(b, df.op, normalize="columns") * 100).round(1)
    return t.reindex(LAT_LABELS, fill_value=0).rename_axis("latency_range_ms")


def size_analysis(df):
    d = df.assign(size_bin_kib=pd.cut(df.size_kib, SIZE_EDGES, labels=SIZE_LABELS))
    t = by_op(d, "latency_ms", "size_bin_kib")[["count", "mean_ms", "p50_ms", "p95_ms", "p99_ms"]]
    corr = {o: spearman(g.size_kib, g.latency_ms) for o, g in df.groupby("op")}
    return t, corr


def intensity_analysis(df):
    win = (df.time_s // WINDOW_S).astype(int)
    g = df.groupby(win)
    w = pd.DataFrame({"requests": g.size(), "iops": g.size() / WINDOW_S,
                      "mean_ms": g.latency_ms.mean(), "p95_ms": g.latency_ms.quantile(0.95)})
    if df.time_s.max() < (w.index[-1] + 1) * WINDOW_S:      # last window is incomplete
        w = w.iloc[:-1]
    w.index.name = "window"
    w.insert(0, "start_h", w.index * WINDOW_S / 3600)
    corr = {"iops_vs_mean": spearman(w.iops, w.mean_ms), "iops_vs_p95": spearman(w.iops, w.p95_ms)}
    q = pd.qcut(w.iops, 4, labels=["Q1 (lowest)", "Q2", "Q3", "Q4 (highest)"])
    levels = w.groupby(q, observed=True).agg(
        windows=("iops", "size"), mean_iops=("iops", "mean"),
        median_window_mean_ms=("mean_ms", "median"), median_window_p95_ms=("p95_ms", "median"))
    levels.index.name = "iops_quartile"
    total_windows = int(np.ceil(df.time_s.max() / WINDOW_S))
    return w, levels, corr, total_windows


def reaccess_analysis(df):
    """First access vs re-access of the same start offset (indirect cache indicator)."""
    seen = df.duplicated(subset=["offset_bytes"], keep="first")   # file is time ordered
    d = df.assign(access=np.where(seen, ACCESS[1], ACCESS[0]))
    t = by_op(d, "latency_ms", "access")[["count", "mean_ms", "p50_ms", "p95_ms", "p99_ms"]]
    share = (d.groupby("op").access.apply(lambda s: (s == ACCESS[1]).mean() * 100).round(1)
             .rename("reaccess_pct"))
    distinct = d.groupby("op").offset_bytes.nunique().rename("distinct_offsets")
    return t, pd.concat([share, distinct], axis=1).rename_axis("op")


def access_pattern_analysis(df, path, label_col):
    lab = pd.read_csv(path)
    if "row_id" not in lab.columns:
        raise SystemExit(f"{path} has no row_id column")
    if label_col is None and "pattern" in lab.columns:
        label_col = "pattern"
    if label_col is None:
        others = [c for c in lab.columns if c != "row_id"]
        if len(others) != 1:
            raise SystemExit(f"Use --label-col to pick the label column from {others}")
        label_col = others[0]
    lab = lab.set_index("row_id")
    if len(lab) != len(df) or not lab.index.isin(df.index).all():
        raise SystemExit(f"{path}: {len(lab)} labels do not match {len(df)} rows by row_id")
    if "Type" in lab.columns:                     # cross-check the row alignment
        mismatch = (lab["Type"].reindex(df.index) != df.op).sum()
        if mismatch:
            raise SystemExit(f"{path}: Type differs from Group 1 data in {mismatch} rows")
    d = df.join(lab[label_col].rename("pattern"))
    return by_op(d, "latency_ms", "pattern")[["count", "mean_ms", "p50_ms", "p95_ms", "p99_ms"]]


# ------------------------------------------------------------------ figures
def style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, color="#e5e5e2", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def plain(axis):
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=DPI)
    plt.close(fig)


def grouped_bars(ax, table, groups, colors, metrics=("p50_ms", "p95_ms", "p99_ms"), log=False):
    x, width = np.arange(len(metrics)), 0.8 / len(groups)
    for i, (g, c) in enumerate(zip(groups, colors)):
        v = table.loc[g, list(metrics)].astype(float)
        bars = ax.bar(x + (i - (len(groups) - 1) / 2) * width, v, width * 0.94, color=c,
                      label=f"{g} (n={int(table.loc[g, 'count']):,})")
        ax.bar_label(bars, fmt="%.3g", fontsize=8, padding=2)
    ax.set_xticks(x, [m.replace("_ms", "").upper() for m in metrics])
    if log:
        ax.set_yscale("log")
        plain(ax.yaxis)
    ax.grid(False, axis="x")
    ax.legend(frameon=False, fontsize=9)


def fig1(stats):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped_bars(ax, stats, OPS, [COLORS[o] for o in OPS],
                 metrics=("mean_ms", "p50_ms", "p95_ms", "p99_ms"))
    ax.set_xticks(range(4), ["Mean", "P50", "P95", "P99"])
    style(ax, "Read vs write response time", "", "Latency (ms)")
    save(fig, "fig1_rw_latency_percentiles.png")


def fig2(df):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    bins = np.geomspace(df.latency_ms[df.latency_ms > 0].min(), df.latency_ms.max(), 70)
    for o in OPS:
        v = np.sort(df.latency_ms[(df.op == o) & (df.latency_ms > 0)])
        axes[0].hist(v, bins=bins, weights=np.full(len(v), 100 / len(v)), histtype="step",
                     linewidth=1.8, color=COLORS[o], label=o)
        axes[1].plot(v, np.arange(1, len(v) + 1) / len(v), color=COLORS[o], linewidth=2, label=o)
    style(axes[0], "Response time distribution", "Latency (ms, log scale)",
          "Share of requests per bin (%)")
    style(axes[1], "Cumulative distribution (CDF)", "Latency (ms, log scale)",
          "Cumulative fraction of requests")
    for p in (0.5, 0.95, 0.99):
        axes[1].axhline(p, color=GREY, linewidth=0.7, linestyle=":")
    for a in axes:
        a.set_xscale("log")
        plain(a.xaxis)
        a.legend(frameon=False)
    save(fig, "fig2_latency_distribution_cdf.png")


def fig3(size_t):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for a, m in zip(axes, ["p50_ms", "p95_ms", "p99_ms"]):
        for o in OPS:
            g = size_t.loc[o].reindex(SIZE_LABELS)
            a.plot(SIZE_LABELS, g[m].where(g["count"] >= MIN_GROUP), marker="o",
                   color=COLORS[o], linewidth=2, label=o)
        style(a, f"{m[:3].upper()} by request size", "Request size (KiB)", "Latency (ms)")
        a.set_ylim(bottom=0)
        a.tick_params(axis="x", rotation=45)
        a.legend(frameon=False)
    fig.text(0.5, 0.005, f"Size groups with fewer than {MIN_GROUP} requests are not plotted.",
             ha="center", fontsize=8, color=GREY)
    save(fig, "fig3_size_vs_latency.png")


def fig4(windows, total_windows):
    full = windows.reindex(range(total_windows))
    t = full.index * WINDOW_S / 3600
    fig = plt.figure(figsize=(12, 6))
    grid = fig.add_gridspec(2, 2, width_ratios=[1.6, 1])
    a1 = fig.add_subplot(grid[0, 0])
    a2 = fig.add_subplot(grid[1, 0], sharex=a1)
    a3 = fig.add_subplot(grid[:, 1])
    a1.plot(t, full.iops.fillna(0), color="#4a4a4a", linewidth=1)
    a2.plot(t, full.mean_ms, color="#4a4a4a", linewidth=1)
    a3.scatter(windows.iops, windows.mean_ms, s=14, alpha=0.5, color=COLORS["Read"],
               edgecolors="white", linewidths=0.3)
    style(a1, f"I/O intensity ({WINDOW_S}-s windows)", "", "IOPS (requests/s)")
    style(a2, "Mean response time per window", "Time (h)", "Latency (ms)")
    style(a3, "IOPS vs mean response time", "IOPS (requests/s, log scale)", "Latency (ms)")
    a3.set_xscale("log")
    plain(a3.xaxis)
    save(fig, "fig4_intensity_vs_latency.png")


def fig_compare(table, groups, name, title_fmt):
    ops = [o for o in OPS if o in table.index.get_level_values(0)]
    fig, axes = plt.subplots(1, len(ops), figsize=(5.8 * len(ops), 4.3), squeeze=False)
    shades = ["#bdbdbd", GREY, "#4a4a4a"]
    for a, o in zip(axes[0], ops):
        present = [g for g in groups if g in table.loc[o].index
                   and table.loc[(o, g), "count"] >= MIN_GROUP]
        colors = shades[:len(present) - 1] + [COLORS[o]]
        grouped_bars(a, table.loc[o], present, colors, log=True)
        style(a, title_fmt.format(op=o), "", "Latency (ms, log scale)")
    save(fig, name)


# ------------------------------------------------------------------ main
def fmt(v):
    return f"{v:,.3f}" if isinstance(v, float) else str(v)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--access-labels", type=Path,
                   help="Group 3 per-request labels (CSV or CSV.GZ with row_id + label column)")
    p.add_argument("--label-col", help="label column in --access-labels (default: pattern "
                   "if present, else the only non-row_id column)")
    args = p.parse_args()
    if not args.data.exists():
        raise SystemExit(f"{args.data} not found - run from the repository root")
    FIG.mkdir(parents=True, exist_ok=True)

    df = load(args.data)
    stats = latency_stats(df)
    dist = distribution(df)
    size_t, size_corr = size_analysis(df)
    windows, levels, int_corr, total_windows = intensity_analysis(df)
    reacc_t, reacc_info = reaccess_analysis(df)

    corr = pd.DataFrame(
        [("size_kib vs latency_ms", o, "per request", size_corr[o]) for o in OPS] +
        [("iops vs mean_ms", "All", f"per {WINDOW_S}-s window", int_corr["iops_vs_mean"]),
         ("iops vs p95_ms", "All", f"per {WINDOW_S}-s window", int_corr["iops_vs_p95"])],
        columns=["pair", "op", "unit", "spearman_rho"])
    tables = {"latency_statistics": stats, "latency_distribution_pct": dist,
              "size_vs_latency": size_t, "intensity_windows": windows,
              "intensity_quartiles": levels, "first_vs_reaccess": reacc_t,
              "reaccess_summary": reacc_info}
    for name, t in tables.items():
        t.round(4).to_csv(OUT / f"{name}.csv")
    corr.round(3).to_csv(OUT / "correlations.csv", index=False)
    active = len(windows)
    pd.Series({"rows": len(df), "time_span_h": round(df.time_s.max() / 3600, 1),
               "windows_total": total_windows, "windows_with_io": active,
               "windows_with_io_pct": round(active / total_windows * 100, 1),
               "median_iops_active_windows": round(windows.iops.median(), 2)},
              name="value").rename_axis("metric").to_csv(OUT / "dataset_overview.csv")

    fig1(stats)
    fig2(df)
    fig3(size_t)
    fig4(windows, total_windows)
    fig_compare(reacc_t, ACCESS, "fig5_first_vs_reaccess.png",
                "{op}: first access vs re-access of same offset")

    if args.access_labels:
        pat = access_pattern_analysis(df, args.access_labels, args.label_col)
        pat.round(4).to_csv(OUT / "access_pattern_latency.csv")
        def order(name):                    # sequential -> near-sequential -> random -> others
            n = str(name).lower()
            return 1 if "near" in n else 0 if "seq" in n else 2 if "rand" in n else 3
        groups = sorted(pat.index.get_level_values(1).unique(), key=lambda g: (order(g), str(g)))
        fig_compare(pat, groups, "fig6_access_pattern_latency.png",
                    "{op}: response time by access pattern")
        print(pat.round(3).to_string())

    print(stats.round(3).to_string())
    print(f"\nResults written to {OUT}/ and {FIG}/")


if __name__ == "__main__":
    main()
