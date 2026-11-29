# Group 2 - Response Time Analysis: Preliminary Results

Data source: hm_1.csv

Data quality: input_rows = 609,311, dropped_non_read_write = 0, dropped_invalid_latency = 0, analyzed_rows = 609,311

## Latency statistics

| operation | count | mean_ms | std_ms | min_ms | p50_ms | p95_ms | p99_ms | max_ms |
|---|---|---|---|---|---|---|---|---|
| All | 609311 | 1.122 | 4.949 | 0.075 | 0.117 | 4.904 | 18.967 | 533.460 |
| Read | 580896 | 1.094 | 4.757 | 0.084 | 0.116 | 4.910 | 17.665 | 533.460 |
| Write | 28415 | 1.698 | 7.890 | 0.075 | 0.204 | 4.045 | 39.912 | 209.951 |

## Read/Write comparison

| metric | Read | Write | write_minus_read_ms | write_over_read |
|---|---|---|---|---|
| mean_ms | 1.094 | 1.698 | 0.604 | 1.552 |
| p50_ms | 0.116 | 0.204 | 0.088 | 1.755 |
| p95_ms | 4.910 | 4.045 | -0.865 | 0.824 |
| p99_ms | 17.665 | 39.912 | 22.247 | 2.259 |

## Response time distribution (% of requests)

| latency_range | Read | Write |
|---|---|---|
| <0.1 ms | 0.018 | 1.397 |
| 0.1-1 ms | 87.413 | 84.107 |
| 1-10 ms | 10.402 | 10.903 |
| 10-100 ms | 2.161 | 3.505 |
| >=100 ms | 0.005 | 0.088 |

## Request size vs response time

| op | size_bin | count | mean_ms | p50_ms | p95_ms | p99_ms |
|---|---|---|---|---|---|---|
| Read | <=4K | 4043 | 1.951 | 0.324 | 8.183 | 19.081 |
| Read | 4-8K | 498656 | 0.430 | 0.113 | 2.291 | 6.923 |
| Read | 8-16K | 3621 | 2.132 | 0.237 | 11.447 | 22.734 |
| Read | 16-32K | 3713 | 4.112 | 0.888 | 15.567 | 38.223 |
| Read | 32-64K | 69675 | 5.314 | 1.148 | 25.534 | 61.302 |
| Read | 64-128K | 832 | 13.357 | 7.852 | 44.836 | 69.037 |
| Read | >128K | 356 | 25.296 | 14.759 | 67.864 | 130.595 |
| Write | <=4K | 1010 | 0.180 | 0.121 | 0.467 | 0.915 |
| Write | 4-8K | 20024 | 1.126 | 0.180 | 2.166 | 28.634 |
| Write | 8-16K | 2354 | 1.030 | 0.264 | 2.105 | 19.191 |
| Write | 16-32K | 637 | 1.256 | 0.402 | 2.471 | 16.739 |
| Write | 32-64K | 3589 | 5.773 | 0.987 | 38.472 | 85.823 |
| Write | 64-128K | 393 | 1.832 | 0.851 | 3.603 | 27.531 |
| Write | >128K | 408 | 2.138 | 1.426 | 3.128 | 27.245 |

## I/O intensity vs response time

| iops_level (low to high) | windows | avg_iops | median_window_mean_ms | median_window_p95_ms |
|---|---|---|---|---|
| Level 1 | 589 | 0.076 | 5.708 | 10.447 |
| Level 2 | 566 | 0.759 | 3.206 | 10.120 |
| Level 3 | 580 | 2.618 | 0.404 | 0.659 |
| Level 4 | 574 | 14.218 | 0.397 | 0.693 |

## First access vs re-access of the same offset (cache proxy)

| op | access | count | mean_ms | p50_ms | p95_ms | p99_ms |
|---|---|---|---|---|---|---|
| Read | First access | 4290 | 3.905 | 0.967 | 13.660 | 59.123 |
| Read | Re-access | 576606 | 1.073 | 0.116 | 4.859 | 17.331 |
| Write | First access | 2987 | 4.057 | 0.445 | 27.917 | 70.245 |
| Write | Re-access | 25428 | 1.421 | 0.195 | 2.903 | 33.605 |

## Preliminary findings

- Read: 580,896 requests (95.3%); mean 1.094 ms, P50 0.116 ms, P95 4.910 ms, P99 17.665 ms.
- Write: 28,415 requests (4.7%); mean 1.698 ms, P50 0.204 ms, P95 4.045 ms, P99 39.912 ms.
- Write mean latency is 1.55x the read mean latency.
- Write P50 latency is 1.75x the read P50 latency.
- Read P95 latency is 1.21x the write P95 latency.
- Write P99 latency is 2.26x the read P99 latency.
- Tail behaviour (all requests): P99/P50 = 161.6x, mean/P50 = 9.56x.
- Read: the most common latency range is 0.1-1 ms (87.4% of requests).
- Write: the most common latency range is 0.1-1 ms (84.1% of requests).
- Read: rank correlation between request size and latency is moderate positive (rho = 0.492). Median latency goes from 0.324 ms (<=4K) to 14.759 ms (>128K).
- Write: rank correlation between request size and latency is strong positive (rho = 0.562). Median latency goes from 0.121 ms (<=4K) to 1.426 ms (>128K).
- Per 60-second window, correlation of IOPS with mean latency is strong negative (rho = -0.551); with P95 latency it is moderate negative (rho = -0.443).
- From the lowest to the highest IOPS level, the median window P95 goes from 10.447 ms to 0.693 ms.
- Read: 99.3% of requests target a start offset that was already accessed earlier (5,228 distinct offsets for 580,896 requests). Median latency: first access 0.967 ms vs re-access 0.116 ms (8.4x).
- Write: 89.5% of requests target a start offset that was already accessed earlier (3,814 distinct offsets for 28,415 requests). Median latency: first access 0.445 ms vs re-access 0.195 ms (2.3x).

Note: correlations describe association only; they do not show that request size or I/O intensity causes the latency difference. The trace does not record cache hits; re-access of the same start offset is only an indirect indicator of caching.

## Preliminary figures

![fig1_rw_comparison](fig1_rw_comparison.png)

![fig2_distribution](fig2_distribution.png)

![fig3_size_vs_latency](fig3_size_vs_latency.png)

![fig4_intensity_vs_latency](fig4_intensity_vs_latency.png)

![fig5_first_vs_reaccess](fig5_first_vs_reaccess.png)
