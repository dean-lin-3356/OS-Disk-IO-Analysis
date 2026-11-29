# Dataset - Group 7

Operating Systems Final Project - Topic 3

Disk I/O and Storage Workload Analysis

## Data Source

MSR Cambridge Block I/O Traces

https://s3.amazonaws.com/cache-datasets/index.html#cache_dataset_txt/2008_msr/


## Download Link

[Download MSR Cambridge Dataset](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr-cambridge1.tar)

## Selected Dataset

- Project Group: Group 7
- Archive: msr-cambridge1.tar
- Selected Trace: hm_1.csv
- Reported Records: 609,311
- Reported Read Operations: 580,896
- Reported Write Operations: 28,415
- Reported Read Ratio: 95.34%
- Reported Write Ratio: 4.66%
- Workload Type: Read-dominant

The statistics above are based on Team 1's
reported results and are subject to final validation.

## Data Units

| Field | Original Unit | Standard Unit |
|---|---|---|
| Timestamp | 100 ns | Relative seconds |
| Offset | Bytes | Bytes |
| Size | Bytes | Bytes / KiB |
| ResponseTime | 100 ns | ms |

The original byte-based request size should
be retained or recovered for locality analysis.

## Unit Conversion

- Timestamp_s = (Timestamp - FirstTimestamp) / 10000000
- Size_KiB = Size_Bytes / 1024
- ResponseTime_ms = ResponseTime / 10000

Do not repeat unit conversions if the input
dataset has already been standardized.

## Responsibilities

| Team | Responsibility |
|---|---|
| Team 1 | Dataset preprocessing and Read/Write analysis |
| Team 2 | Response Time and latency analysis |
| Team 3 | Storage Access Patterns and Locality |
| Team 4 | Project management and report integration |

## Data Sharing Rules

- All teams must use hm_1.csv.
- All teams must use the same cleaned dataset version.
- Field definitions and units must be consistent.
- All preprocessing and analysis methods must be documented.
- Final results must be reproducible.
- Preliminary hm_0 results are excluded from the final report.

## Current Progress

- [x] Dataset source identified
- [x] Download link provided
- [x] Selected trace confirmed: hm_1.csv
- [x] Initial preprocessing reported by Team 1
- [ ] Final dataset validation
- [ ] Team 1 results verified
- [ ] Team 2 analysis updated to hm_1
- [ ] Team 3 analysis completed
- [ ] Final report and website integration
