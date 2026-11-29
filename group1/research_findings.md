# Group 1 — Week 2: I/O workload analysis

## Dataset and method

We analyzed all 609,311 records in `hm_1_cleaned.csv` (MSR Cambridge, host `hm`, logical disk 1). The trace spans 595,583.6588 seconds (6.89 days). Timestamp is relative seconds, Size is KiB and ResponseTime is milliseconds; these units were already converted during preprocessing. No additional sampling, filtering or duplicate removal was performed. The four exact repeated rows retained in preprocessing are included.

## Results

| Metric | Read | Write |
|---|---:|---:|
| Requests | 580,896 | 28,415 |
| Share of requests | 95.34% | 4.66% |
| Mean size (KiB) | 14.93 | 19.96 |
| Median size (KiB) | 8 | 8 |
| Most common size (KiB) | 8 | 8 |
| Max size (KiB) | 512 | 256 |

### 1. Read / Write ratio

![Read/write ratio](figures/read_write_ratio.png)

The trace is read-intensive: 95.34% of the requests are reads. Writes represent only 4.66% of the operations. The class imbalance should be considered in comparisons with the other groups.

### 2. Request size distribution

![Request sizes](figures/request_size_distribution.png)

The most common request size is 8 KiB, accounting for 85.10% of all requests. The chart shows the ten most frequent exact sizes and combines the rest under Other; the complete exact-size frequency table is in `request_size_distribution.csv`. The y-axis is logarithmic to show less frequent sizes.

### 3. IOPS over time

![IOPS over time](figures/iops_over_time.png)

Across 595,584 one-second bins, the mean request issue rate is 1.0230 IOPS, while the maximum one-second rate is 3,681 IOPS. 12,064 bins contain at least one request; 97.97% contain no recorded request issues. The peak plotted 60-second-window average is 491.97 IOPS. This indicates a bursty request arrival pattern rather than a steady workload.

IOPS counts request issue timestamps, not completion events or device utilization. Empty issue bins do not prove that the device was idle. Time bins are left-closed, right-open, relative to the first request. The final one-second bin is counted as a full second; the final 60-second group uses its actual number of included one-second bins (24 seconds). Zero-count bins are included in the averages.

### 4. Read / Write size comparison

![Read/write sizes](figures/read_write_size.png)

Both operation types have a median size of 8 KiB. Reads and writes use 8 KiB and 8 KiB most frequently, respectively. The mean write size (19.96 KiB) is higher than the mean read size (14.93 KiB). The figure normalizes the counts separately within Read and Write to avoid hiding the smaller write population.

## Conclusion and limitations

The selected volume shows read-heavy, mostly small-request and bursty traffic. For the latency and access-pattern groups, the operation mix and size distribution provide useful context when comparing results. These findings describe only `hm_1`, not the entire MSR Cambridge dataset; neither cache behavior, device saturation nor the cause of latency can be established from these workload metrics alone.

## Reference

D. Narayanan, A. Donnelly, and A. Rowstron, *Write Off-Loading: Practical Power Management for Enterprise Storage*, FAST 2008. [USENIX paper](https://www.usenix.org/legacy/event/fast08/tech/full_papers/narayanan/narayanan.pdf).
