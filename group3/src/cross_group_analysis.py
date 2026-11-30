"""Cross-group analysis: response time by Group 3 access pattern.

Joins Group 3's per-request labels (results/access_labels_hm_1.csv.gz) with the
ResponseTime column of Group 1's cleaned trace on row_id, then compares latency
for sequential, near-sequential and random requests (reads and writes together).

Outputs (in group3/results/):
    cross_group_pattern_latency.csv
    figures/fig7_pattern_vs_responsetime.png
    figures/fig8_latency_p95_p99.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PATTERNS = ["sequential", "near-sequential", "random"]
LABELS = ["Sequential", "Near-sequential", "Random"]
COLOR_P95 = "#2864A3"
COLOR_P99 = "#D97732"


def get_project_paths(trace_path=None, volume="hm_1"):
    """Resolve paths relative to this file, so it runs from any working directory."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    group3_dir = os.path.abspath(os.path.join(script_dir, ".."))
    repo_root = os.path.abspath(os.path.join(group3_dir, ".."))
    labels_path = os.path.join(group3_dir, "results", f"access_labels_{volume}.csv.gz")
    if trace_path is None:
        trace_path = os.path.join(repo_root, "group1", "hm_1_cleaned.zip")
    results_dir = os.path.join(group3_dir, "results")
    return labels_path, trace_path, results_dir


def load_and_merge_datasets(labels_path, trace_path):
    """Join the access labels with ResponseTime (ms) from Group 1's cleaned file."""
    if not os.path.exists(labels_path):
        raise FileNotFoundError(f"Missing {labels_path}. Run group3/run_all.py first.")
    if not os.path.exists(trace_path):
        raise FileNotFoundError(f"Missing {trace_path}. Group 1's cleaned dataset is required.")
    labels = pd.read_csv(labels_path)
    base = pd.read_csv(trace_path)
    base["row_id"] = base.index  # row_id = 0-based row number in Group 1's file
    merged = labels[["row_id", "pattern", "Type"]].merge(
        base[["row_id", "ResponseTime"]], on="row_id", validate="one_to_one"
    )
    if len(merged) != len(labels):
        raise ValueError("row_id join lost rows; labels and trace do not match.")
    # The first request has no previous request, so it has no pattern.
    return merged[merged["pattern"].isin(PATTERNS)]


def compute_statistics(df):
    """Count, mean, P50, P95 and P99 of ResponseTime (ms) for each access pattern."""
    stats = (
        df.groupby("pattern")["ResponseTime"]
        .agg(count="count", mean_ms="mean", p50_ms="median",
             p95_ms=lambda x: np.percentile(x, 95),
             p99_ms=lambda x: np.percentile(x, 99))
        .reindex(PATTERNS)
        .reset_index()
    )
    stats["share_pct"] = 100 * stats["count"] / stats["count"].sum()
    return stats


def plot_fig7_boxplot(df, output_path):
    """Fig 7: latency distribution per pattern (box = P25-P75, whiskers = P5-P95)."""
    data = [df.loc[df["pattern"] == p, "ResponseTime"].to_numpy() for p in PATTERNS]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.boxplot(data, whis=(5, 95), showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#dfe7f1", color="#333333"),
               medianprops=dict(color=COLOR_P99, linewidth=1.8))
    ax.set_xticks(range(1, len(LABELS) + 1), LABELS)
    ax.set_yscale("log")
    ax.set_title("Response Time by Access Pattern (hm_1, all requests)")
    ax.set_xlabel("Access pattern (Group 3 labels)")
    ax.set_ylabel("Response time (ms, log scale)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


def plot_fig8_barchart(stats, output_path):
    """Fig 8: P95 and P99 response time per pattern."""
    p95, p99 = stats["p95_ms"].to_numpy(), stats["p99_ms"].to_numpy()
    ratio = p99[PATTERNS.index("random")] / p99[PATTERNS.index("sequential")]
    x, w = np.arange(len(PATTERNS)), 0.35
    fig, ax = plt.subplots(figsize=(8, 5))
    bars95 = ax.bar(x - w / 2, p95, w, label="P95", color=COLOR_P95)
    bars99 = ax.bar(x + w / 2, p99, w, label="P99", color=COLOR_P99)
    for bars in (bars95, bars99):
        for b in bars:
            ax.annotate(f"{b.get_height():.2f}", xy=(b.get_x() + b.get_width() / 2, b.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
    ax.set_xticks(x, LABELS)
    ax.set_ylabel("Response time (ms)")
    ax.set_title(f"Tail Latency by Access Pattern: random P99 is {ratio:.1f}x sequential")
    ax.set_ylim(0, max(p99) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)
    return ratio


def run_cross_group_analysis(trace_path=None, volume="hm_1"):
    labels_path, trace_path, results_dir = get_project_paths(trace_path, volume)
    fig_dir = os.path.join(results_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    merged = load_and_merge_datasets(labels_path, trace_path)
    stats = compute_statistics(merged)
    stats.to_csv(os.path.join(results_dir, "cross_group_pattern_latency.csv"),
                 index=False, float_format="%.4f")

    plot_fig7_boxplot(merged, os.path.join(fig_dir, "fig7_pattern_vs_responsetime.png"))
    ratio = plot_fig8_barchart(stats, os.path.join(fig_dir, "fig8_latency_p95_p99.png"))

    print("Response time by access pattern (ms):")
    print(stats.round(3).to_string(index=False))
    print(f"Random / sequential P99 ratio: {ratio:.2f}")
    return stats


if __name__ == "__main__":
    run_cross_group_analysis()
