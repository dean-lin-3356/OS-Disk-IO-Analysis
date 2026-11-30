# Group 3: Storage Access Patterns and Disk Scheduling (RQ3)

Locality analysis and FCFS / SSTF / LOOK scheduling simulation on the project's common trace, MSR Cambridge `hm_1`.

## Layout

```
run_all.py               # one command: analysis + figures + tables
src/trace_io.py          # reads Group 1's cleaned CSV (or a raw MSR trace), unit conversion
src/locality.py          # jump distance, sequential/random shares, hot regions, block reuse
src/schedulers.py        # FCFS, SSTF, LOOK, queue model based on overlapping requests
src/cross_group_analysis.py  # access pattern vs response time (Fig 7, Fig 8), run by run_all.py
tests/                   # unit tests (textbook example + queue model)
results/                 # generated: figures/*.png, results.md, results.json, access_labels_hm_1.csv.gz
docs/group3_section.md   # Methodology / Results / Discussion for the report
```

## Run (from the repository root)

```bash
pip install -r group3/requirements.txt
python -m pytest -q group3/tests
python group3/run_all.py group1/hm_1_cleaned.zip --origin-filetime 128166477394345573
```

Takes about 30 seconds. `--origin-filetime` is the first request's original FILETIME from `group1/README_cleaning.md`; it is only used to print UTC start and end times.

## Data

- Input: `group1/hm_1_cleaned.zip` (Group 1, `clean_dataset.py`), 609,311 requests.
- Units in that file: Timestamp in seconds from the first request, Offset in bytes, Size in KiB, ResponseTime in ms. `trace_io.py` converts Size back to bytes, because the locality metrics work on byte addresses.
- Original source: MSR Cambridge traces (Narayanan et al., FAST 2008), through https://github.com/cacheMon/cache_dataset.

## Per-request labels for other groups

`results/access_labels_hm_1.csv.gz` has one row per request, joined on `row_id` (0-based row number in Group 1's cleaned file):
`row_id, Type, gap_bytes, pattern (first / sequential / near-sequential / random), block_reused, hot_region_top10`.
