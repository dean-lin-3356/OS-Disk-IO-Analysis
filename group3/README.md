# Dataset - Group 7

Operating Systems Final Project - Topic 3

Disk I/O and Storage Workload Analysis

## Data Source

MSR Cambridge Block I/O Traces

[https://github.com/cacheMon/cache_dataset](https://s3.amazonaws.com/cache-datasets/index.html#cache_dataset_txt/2008_msr/)

## Download Link

[Download MSR Cambridge Dataset](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr-cambridge1.tar)

## Dataset Information

- Project Group: Group 7
- Archive: msr-cambridge1.tar
- Archive Size: Approximately 3 GB
- Proposed Common Trace: hm_0.csv
- Preliminary Record Count: 3,993,316
- Data Cleaning: In Progress
- Record Count Verification: Pending

The preliminary record count was reported by Team 2
and must be verified by Team 1 using the original data.

## Data Fields

| Field | Original Unit | Standard Unit |
|---|---|---|
| Timestamp | 100 ns | seconds (relative time) |
| Hostname | - | - |
| DiskNumber | - | - |
| Type | Read/Write | Read/Write |
| Offset | Bytes | Bytes |
| Size | Bytes | Bytes and KiB |
| ResponseTime | 100 ns | ms |

## Unit Conversion

- Timestamp_s = (Timestamp - FirstTimestamp) / 10000000
- Size_KiB = Size / 1024
- ResponseTime_ms = ResponseTime / 10000

The original Offset and Size values in Bytes
should be retained for locality analysis.

## Responsibilities

| Team | Responsibility |
|---|---|
| Team 1 | Dataset preprocessing and Read/Write analysis |
| Team 2 | Response Time analysis |
| Team 3 | Locality and optional Disk Scheduling simulation |
| Team 4 | Project management, validation and report integration |

## Data Sharing Rules

- All teams must use the same selected trace.
- All teams must use the same cleaned dataset version.
- Field names and units must remain consistent.
- Original byte-based Offset and Size must be retained.
- All preprocessing rules must be documented.
- Preliminary results must be verified using the final dataset.

## Current Progress

- [x] Dataset source identified
- [x] Download link provided
- [x] Original units confirmed by Team 1
- [x] Preliminary latency analysis by Team 2
- [ ] Final trace selection confirmed
- [ ] Original record count verified
- [ ] Data cleaning completed
- [ ] Standardized dataset shared
- [ ] All analysis results verified

Current Stage: Week 2 - Preliminary Analysis
