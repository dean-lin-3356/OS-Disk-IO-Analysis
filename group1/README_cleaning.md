# Group 1 — Week 2: MSR Cambridge I/O trace preprocessing

## Dataset
- Archive: msr-cambridge1.tar (as selected by the team)
- Trace: hm_1.csv.gz; host hm, logical disk 1
- Source MD5: 46322a1157bf1577678c7e6e123f423e (matches supplied MD5.txt)
- Original compressed size: 5,135,962 bytes (4.90 MiB)
- Records: 609,311; Read 580,896; Write 28,415
- Time span: 595583.6587913 seconds

## Output schema
The CSV includes a header and preserves the original column names.

| Field | Original unit | Output unit |
|---|---|---|
| Timestamp | Windows FILETIME (100 ns) | Relative seconds from first request |
| Hostname | hostname | unchanged |
| DiskNumber | logical disk number | unchanged |
| Type | Read/Write | unchanged |
| Offset | bytes | bytes |
| Size | bytes | KiB (1024 bytes) |
| ResponseTime | Windows FILETIME duration (100 ns) | milliseconds |

Timestamp origin: 128166477394345573 (original integer FILETIME). Subtract before converting to seconds. Size = raw / 1024. ResponseTime = raw / 10000. Do not apply these conversions again to the cleaned output.

## Validation and cleaning
- Source checksum verified; no missing values, invalid operation types, negative offsets, nonpositive request sizes, negative/zero response times, or out-of-order timestamps observed.
- Four subsequent rows exactly match earlier rows; retained because no unique request ID establishes whether these are duplicate captures.
- No records removed; no outlier trimming, sampling, or imputation applied.
- Source records are time ordered. Stable sorting preserves ordering among equal timestamps.
- Read/write imbalance should be disclosed in comparative analysis.

## Reproduce locally
Python 3.11+ and pandas:

```sh
python -m pip install pandas
python clean_dataset.py hm_1.csv.gz hm_1_cleaned.csv
```

## Attribution and distribution
Source documentation requests attribution to Narayanan, Donnelly and Rowstron, *Write Off-Loading: Practical Power Management for Enterprise Storage*, FAST 2008.
https://www.usenix.org/legacy/event/fast08/tech/full_papers/narayanan/narayanan.pdf

The supplied DISCLAIMER.txt restricts reproduction and transmission without permission. Check applicable terms and obtain authorization before redistributing raw or cleaned data; share this preprocessing script and have authorized recipients obtain the original trace and regenerate it locally. Do not upload trace data to a public repository without authorization.
