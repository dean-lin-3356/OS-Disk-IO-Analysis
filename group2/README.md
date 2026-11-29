# Group 2 - Response Time Analysis

Response-time (latency) analysis of the MSR Cambridge `hm_1` trace (609,311 requests),
using the shared cleaned data `group1/hm_1_cleaned.zip`. No rows are filtered.

## How to run

From the **repository root**:

```bash
pip install -r group2/requirements.txt
python group2/latency_analysis.py --access-labels group3/results/access_labels_hm_1.csv.gz
```

Runs in about 15 seconds. `--access-labels` adds the comparison by Group 3's access pattern
(Figure 6); it joins on `row_id`, uses the `pattern` column, and stops if the `Type` of any row
differs from Group 1's data. Without it, Figures 1–5 are still produced.

## Files

| Path | Content |
|---|---|
| `latency_analysis.py` | All analyses and figures |
| `requirements.txt` | Python packages |
| `results/*.csv` | Tables behind every number in the report |
| `results/figures/fig*.png` | Figures (200 dpi) |
| `docs/group2_section.md` | Report section (Methodology / Results / Discussion / Limitations) |

## Output tables

| File | Content |
|---|---|
| `dataset_overview.csv` | Rows, time span, active 60-s windows, median IOPS |
| `latency_statistics.csv` | Count, share, mean, P50/P95/P99, max for All / Read / Write |
| `latency_distribution_pct.csv` | Share of requests per latency range (%) |
| `size_vs_latency.csv` | Latency by request-size group (KiB) |
| `intensity_windows.csv` | Per 60-s window: requests, IOPS, mean and P95 latency |
| `intensity_quartiles.csv` | Windows grouped by IOPS quartile |
| `correlations.csv` | Spearman correlations (size vs latency, IOPS vs latency) |
| `first_vs_reaccess.csv`, `reaccess_summary.csv` | First access vs re-access of the same offset |
| `access_pattern_latency.csv` | Latency by Group 3 access pattern (with `--access-labels`) |

## Conventions

Follows the project conventions: time in s (h for whole-week plots), size in KiB,
latency in ms with P50/P95/P99, KiB/MiB/GiB (base 1024), percentages to one decimal,
Read `#2f6db5`, Write `#d9822b`. `row_id` = row number of the cleaned file, from 0.
