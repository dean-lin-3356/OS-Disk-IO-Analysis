# Group 2 - Response Time Analysis: Preliminary Results

Data source: hm_0.csv

Data quality: input_rows = 3,993,316, dropped_non_read_write = 0, dropped_invalid_latency = 0, analyzed_rows = 3,993,316

## Latency statistics

| operation | count | mean_ms | std_ms | min_ms | p50_ms | p95_ms | p99_ms | max_ms |
|---|---|---|---|---|---|---|---|---|
| All | 3993316 | 1.386 | 11.290 | 0.064 | 0.138 | 6.167 | 15.030 | 1,788.724 |
| Read | 1417748 | 2.886 | 13.196 | 0.067 | 0.380 | 9.366 | 21.647 | 1,742.499 |
| Write | 2575568 | 0.560 | 9.992 | 0.064 | 0.121 | 0.406 | 7.274 | 1,788.724 |

## Read/Write comparison

| metric | Read | Write | write_minus_read_ms | write_over_read |
|---|---|---|---|---|
| mean_ms | 2.886 | 0.560 | -2.326 | 0.194 |
| p50_ms | 0.380 | 0.121 | -0.258 | 0.320 |
| p95_ms | 9.366 | 0.406 | -8.960 | 0.043 |
| p99_ms | 21.647 | 7.274 | -14.373 | 0.336 |

## Response time distribution (% of requests)

| latency_range | Read | Write |
|---|---|---|
| <0.1 ms | 27.299 | 35.069 |
| 0.1-1 ms | 31.604 | 62.403 |
| 1-10 ms | 36.613 | 1.873 |
| 10-100 ms | 4.385 | 0.603 |
| >=100 ms | 0.099 | 0.052 |

## Request size vs response time

| op | size_bin | count | mean_ms | p50_ms | p95_ms | p99_ms |
|---|---|---|---|---|---|---|
| Read | <=4K | 1213749 | 2.510 | 0.299 | 8.346 | 19.663 |
| Read | 4-8K | 43530 | 4.410 | 1.216 | 12.596 | 28.592 |
| Read | 8-16K | 37095 | 5.447 | 2.874 | 14.269 | 34.099 |
| Read | 16-32K | 85154 | 5.693 | 3.657 | 14.580 | 34.862 |
| Read | 32-64K | 32052 | 3.424 | 0.829 | 11.236 | 26.560 |
| Read | 64-128K | 2320 | 5.746 | 2.487 | 18.181 | 27.809 |
| Read | >128K | 3848 | 11.208 | 8.994 | 26.656 | 41.425 |
| Write | <=4K | 1975378 | 0.299 | 0.106 | 0.257 | 5.994 |
| Write | 4-8K | 209709 | 0.346 | 0.116 | 0.258 | 6.784 |
| Write | 8-16K | 143638 | 0.359 | 0.145 | 0.275 | 7.485 |
| Write | 16-32K | 41248 | 0.641 | 0.281 | 0.412 | 9.591 |
| Write | 32-64K | 205587 | 3.415 | 0.354 | 6.155 | 62.563 |
| Write | 64-128K | 5 | 4.479 | 0.674 | 16.211 | 19.318 |
| Write | >128K | 3 | 11.515 | 1.431 | 28.793 | 31.225 |

## I/O intensity vs response time

| iops_level (low to high) | windows | avg_iops | median_window_mean_ms | median_window_p95_ms |
|---|---|---|---|---|
| Level 1 | 2550 | 2.214 | 0.148 | 0.303 |
| Level 2 | 2523 | 2.757 | 0.176 | 0.304 |
| Level 3 | 2512 | 4.297 | 0.209 | 0.311 |
| Level 4 | 2494 | 17.303 | 0.311 | 0.424 |

## Preliminary findings

- Read: 1,417,748 requests (35.5%); mean 2.886 ms, P50 0.380 ms, P95 9.366 ms, P99 21.647 ms.
- Write: 2,575,568 requests (64.5%); mean 0.560 ms, P50 0.121 ms, P95 0.406 ms, P99 7.274 ms.
- Read mean latency is 5.15x the write mean latency.
- Read P50 latency is 3.13x the write P50 latency.
- Read P95 latency is 23.08x the write P95 latency.
- Read P99 latency is 2.98x the write P99 latency.
- Tail behaviour (all requests): P99/P50 = 108.8x, mean/P50 = 10.03x.
- Read: the most common latency range is 1-10 ms (36.6% of requests).
- Write: the most common latency range is 0.1-1 ms (62.4% of requests).
- Read: rank correlation between request size and latency is moderate positive (rho = 0.454). Median latency goes from 0.299 ms (<=4K) to 8.994 ms (>128K).
- Write: rank correlation between request size and latency is moderate positive (rho = 0.437). Median latency goes from 0.106 ms (<=4K) to 0.354 ms (32-64K).
- Per 60-second window, correlation of IOPS with mean latency is moderate positive (rho = 0.371); with P95 latency it is weak positive (rho = 0.280).
- From the lowest to the highest IOPS level, the median window P95 goes from 0.303 ms to 0.424 ms.

Note: correlations describe association only; they do not show that request size or I/O intensity causes the latency difference.

## Preliminary figures

![fig1_rw_comparison](fig1_rw_comparison.png)

![fig2_distribution](fig2_distribution.png)

![fig3_size_vs_latency](fig3_size_vs_latency.png)

![fig4_intensity_vs_latency](fig4_intensity_vs_latency.png)
