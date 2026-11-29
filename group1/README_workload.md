# Group 1 — Week 2 workload analysis

## Inputs
Use `hm_1_cleaned.csv`, produced from the original `hm_1.csv.gz` by the Group 1 preprocessing script. The input CSV has the original seven column names and already converted units: Timestamp = relative seconds, Size = KiB, ResponseTime = ms, Offset = bytes. Do not convert them again. The raw and cleaned traces are deliberately excluded from this package.

## Reproduce the results
Python 3.11+ is recommended. From the `group1/` directory:

```sh
python -m pip install -r requirements_workload.txt
python workload_analysis.py /path/to/hm_1_cleaned.csv
```

On Windows, if the cleaned CSV is in Downloads, supply its actual path in quotes, for example `python workload_analysis.py "C:\Users\YOUR_NAME\Downloads\hm_1_cleaned.csv"`.

The script writes the outputs below alongside itself by default; use `--output` to choose another directory. It processes all valid input rows without sampling or trimming. IOPS is the rate of issued requests, not completed operations; the timeline uses non-overlapping 60-second windows with zero-count seconds included. The final window uses the number of covered one-second bins.

## Outputs
- `analysis_summary.csv`: overall and per-operation counts, proportions, size statistics, transfer volume and IOPS statistics.
- `request_size_distribution.csv`: exact size frequencies and percentages (Read, Write, Total).
- `iops_60s.csv`: time windows, counts and mean issue rates per second; End_s_exclusive is the right-open boundary.
- `figures/`: four PNG figures.
- `research_findings.md`: interpretation, figure links, limitations and citation.

## Repository upload
Extract the archive, then upload the **contents** of its `group1/` folder to the project's existing `group1/` folder. Keep the `figures/` subfolder intact. Do not replace the existing preprocessing script or README. Check the dataset's distribution terms and obtain any required permission before publishing trace data or derived outputs. This package does not contain individual I/O records.

Reference: D. Narayanan, A. Donnelly, A. Rowstron, *Write Off-Loading: Practical Power Management for Enterprise Storage*, FAST 2008. https://www.usenix.org/legacy/event/fast08/tech/full_papers/narayanan/narayanan.pdf
