# Response Time Investigation (Group 2)

## Methodology

**Data.** All 609,311 requests of the MSR Cambridge `hm_1` trace [1], taken from the shared
cleaned file `group1/hm_1_cleaned.zip`. No rows were filtered. The trace covers 165.4 h
(`results/dataset_overview.csv`).

**Response time.** The `ResponseTime` field is the time from issuing an I/O request to its
completion, recorded at the Windows block-device layer. Group 1 converted it from 100-ns
units to milliseconds. We report P50, P95 and P99 rather than only the mean, because the
distribution is strongly right-skewed. Percentiles use linear interpolation (NumPy default).

**Comparisons.**

1. *Read vs write*: summary statistics and distributions per operation type.
2. *Request size*: requests grouped into size ranges (KiB); Spearman rank correlation between
   size and latency per operation.
3. *I/O intensity*: the trace is split into 60-s windows; IOPS = requests per window / 60.
   Windows without any request are excluded, and so is the final incomplete window. Windows
   are grouped into IOPS quartiles, and Spearman correlation is computed between window IOPS
   and window mean / P95 latency.
4. *First access vs re-access*: in time order, a request is a *re-access* if its start offset
   has appeared in any earlier request (read or write), otherwise a *first access*. This is an
   indirect indicator of caching, since the trace does not record cache hits.
5. *Access pattern*: Group 3 labels every request as sequential, near-sequential or random
   (`group3/results/access_labels_hm_1.csv.gz`, see the Storage Access Patterns section for the
   definitions). We join these labels to our latency data by `row_id` and check that the
   operation type of every row matches.

All numbers below come from `group2/results/`; figures are in `group2/results/figures/`.
Reproduce from the repository root with
`python group2/latency_analysis.py --access-labels group3/results/access_labels_hm_1.csv.gz`.

## Results

### Read vs write

| | Requests | Share | Mean (ms) | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| All | 609,311 | 100.0% | 1.122 | 0.117 | 4.904 | 18.967 |
| Read | 580,896 | 95.3% | 1.094 | 0.116 | 4.910 | 17.665 |
| Write | 28,415 | 4.7% | 1.698 | 0.204 | 4.045 | 39.912 |

*Table 1. Response time by operation type (`results/latency_statistics.csv`).*

![Figure 1](../results/figures/fig1_rw_latency_percentiles.png)

*Figure 1. Mean, P50, P95 and P99 response time (ms) of read and write requests.*

Typical (P50) latency is low for both operations: 0.116 ms for reads and 0.204 ms for writes.
The difference is mainly in the tail: write P99 (39.912 ms) is about 2.3 times read P99
(17.665 ms). Over all requests, P99 is about 162 times P50, and the mean is about 9.6 times P50.

![Figure 2](../results/figures/fig2_latency_distribution_cdf.png)

*Figure 2. Response-time distribution (left) and cumulative distribution (right) of read and
write requests, log-scale x-axis (ms). Dotted lines mark the 50th, 95th and 99th percentiles.*

87.4% of reads and 84.1% of writes complete in 0.1–1 ms; 2.2% of reads and 3.5% of writes
take 10–100 ms (`results/latency_distribution_pct.csv`).

### Request size

![Figure 3](../results/figures/fig3_size_vs_latency.png)

*Figure 3. P50, P95 and P99 response time (ms) by request size (KiB) for reads and writes.
Size groups with fewer than 100 requests are not plotted.*

Latency increases with request size. The Spearman correlation between size and latency is
0.492 for reads and 0.562 for writes (`results/correlations.csv`). Read P50 rises from
0.113 ms in the 4–8 KiB group, which holds 498,656 of the 580,896 reads (85.8%), to
14.759 ms for requests above 128 KiB (`results/size_vs_latency.csv`). Writes of 32–64 KiB
show a long tail (P95 38.472 ms, P99 85.823 ms).

### I/O intensity

| IOPS quartile | Windows | Mean IOPS | Median of window mean (ms) | Median of window P95 (ms) |
|---|---:|---:|---:|---:|
| Q1 (lowest) | 589 | 0.08 | 5.708 | 10.447 |
| Q2 | 566 | 0.76 | 3.206 | 10.120 |
| Q3 | 580 | 2.62 | 0.404 | 0.659 |
| Q4 (highest) | 574 | 14.22 | 0.397 | 0.693 |

*Table 2. Response time of 60-s windows grouped by IOPS quartile (`results/intensity_quartiles.csv`).*

![Figure 4](../results/figures/fig4_intensity_vs_latency.png)

*Figure 4. I/O intensity and response time over the trace in 60-s windows: IOPS over time
(top left), mean response time per window (bottom left; gaps are windows without I/O), and
IOPS vs mean response time per window (right, log-scale x-axis).*

The workload is light and intermittent: only 2,309 of 9,927 windows (23.3%) contain any I/O,
and the median IOPS of those windows is 1.72 (`results/dataset_overview.csv`). Counter to
the usual expectation, busier windows have *lower* latency: Spearman correlation between
window IOPS and mean latency is −0.551, and −0.443 for P95 (`results/correlations.csv`).

### First access vs re-access

| | First access: requests | First access: P50 (ms) | Re-access: requests | Re-access: P50 (ms) |
|---|---:|---:|---:|---:|
| Read | 4,290 | 0.967 | 576,606 | 0.116 |
| Write | 2,987 | 0.445 | 25,428 | 0.195 |

*Table 3. Response time of first access vs re-access of the same start offset
(`results/first_vs_reaccess.csv`).*

![Figure 5](../results/figures/fig5_first_vs_reaccess.png)

*Figure 5. P50, P95 and P99 response time (ms, log scale) of first access vs re-access of the
same start offset, for reads (left) and writes (right).*

99.3% of reads target a start offset that was accessed before; the 580,896 reads touch only
5,228 distinct offsets (`results/reaccess_summary.csv`). Re-accessed reads have a P50 about
8.4 times lower than first accesses (0.116 vs 0.967 ms), and lower P95 and P99 as well.

### Access pattern

| | Pattern | Requests | Mean (ms) | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---:|---:|---:|---:|---:|
| Read | Sequential | 9,859 | 0.581 | 0.122 | 2.671 | 6.020 |
| Read | Near-sequential | 45,212 | 0.551 | 0.116 | 2.830 | 8.634 |
| Read | Random | 525,824 | 1.151 | 0.116 | 5.078 | 19.153 |
| Write | Sequential | 272 | 1.952 | 0.394 | 6.978 | 33.221 |
| Write | Near-sequential | 2,632 | 2.036 | 0.230 | 5.504 | 51.945 |
| Write | Random | 25,511 | 1.661 | 0.201 | 3.333 | 39.251 |

*Table 4. Response time by Group 3 access pattern (`results/access_pattern_latency.csv`).
The first request of the trace has no predecessor and is labelled "first"; it is listed in the
CSV but not here.*

![Figure 6](../results/figures/fig6_access_pattern_latency.png)

*Figure 6. P50, P95 and P99 response time (ms, log scale) by access pattern, for reads (left)
and writes (right).*

For reads, the typical request is equally fast in all three patterns (P50 0.116–0.122 ms).
Random reads differ only in the tail: their P95 (5.078 ms) is about 1.9 times and their P99
(19.153 ms) about 3.2 times that of sequential reads, and their mean is about 2.0 times higher.
Writes show no consistent ordering: random writes have the lowest P50 and P95, and the
sequential group contains only 272 requests.

## Discussion

**Caching dominates latency.** A P50 of about 0.1 ms is far below the seek plus rotational
delay of a mechanical disk, which is several milliseconds. Most requests are therefore likely
served from a cache. Because the trace is recorded below the Windows file-system cache, these
are hits in the storage controller or disk cache, not in the OS page cache. The small working
set (5,228 distinct read offsets) and the much faster re-accesses support this: `hm_1` shows
strong temporal locality, and a cache of modest size can hold most of its hot data.

**Why busier windows are faster.** In queueing terms, latency should rise with load. Here it
does the opposite, which suggests that the disk is far from saturation and that latency depends
on cache hit rate, not on queueing. A plausible explanation is that bursts consist mostly of
repeated reads of hot data, while quiet periods contain isolated requests that miss the cache.
This is a hypothesis: we have not yet measured re-access share per IOPS quartile.

**Random access is slower only when the cache misses.** On a mechanical disk, a random request
normally pays an extra seek, so random I/O is expected to be slower. In `hm_1` this holds only
in the tail. Because almost all reads re-access a small set of offsets, most random reads are
served from cache, where position on the disk does not matter, and their median equals that of
sequential reads. The seek penalty appears only in the minority of requests that reach the
platter, which raises P95 and P99. The physical location of a request therefore matters much
less than whether its data is already cached.

**Size and transfer time.** Larger requests need longer data transfer and are less likely to
be fully cached, which matches the positive size–latency correlation.

**Writes.** Writes are only 4.7% of requests, but their P99 is higher than that of reads.
Write-back caching lets most writes complete quickly. When data must actually be written to the
platter, for example when the write cache is flushed, a write waits for the physical operation
and produces occasional long delays.

## Limitations

- One volume (`hm_1`) from 2007 with mechanical disks; values do not transfer directly to SSDs.
- Response time is measured at the block-device layer: it includes device queueing but excludes
  requests served by the OS file-system cache.
- The trace does not record cache hits. "Re-access" is an indirect indicator and only matches
  identical start offsets, not partially overlapping requests.
- Correlations show association, not causation.
- Access-pattern labels come from Group 3 and depend on their thresholds; the comparison is
  descriptive and does not control for request size or cache state.
- Reads (95.3%) dominate the workload; write statistics rest on 28,415 requests, and some write
  size groups contain fewer than 1,000 requests.

## References

[1] D. Narayanan, A. Donnelly, and A. Rowstron, "Write Off-Loading: Practical Power Management
for Enterprise Storage," in *Proc. 6th USENIX Conference on File and Storage Technologies
(FAST '08)*, 2008.
