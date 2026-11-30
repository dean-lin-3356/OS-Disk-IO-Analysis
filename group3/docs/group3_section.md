# RQ3: Storage Access Locality and Simplified Disk Scheduling

**Research question.** What locality patterns can we observe in a real block I/O trace, and how do they change the results of simplified FCFS, SSTF and LOOK scheduling simulations?

This part covers **Task 4 (Access Patterns)** and the **optional scheduling simulation**. We keep the two apart on purpose. Section 2.1 reports what the trace actually shows. Section 2.2 reports what a simplified model predicts. Only 2.1 is a measurement.

---

## 1. Methodology

### 1.1 Data

| Item | Value |
|---|---|
| Source | MSR Cambridge block I/O traces [1], reached through the course-designated catalog cacheMon/cache_dataset [4], archive `msr-cambridge1.tar` |
| Trace | `hm_1` (hardware monitoring server, logical disk 1) [1], the common trace for the whole project |
| Input file | `hm_1_cleaned.csv` produced by Group 1's `clean_dataset.py` (source MD5 checked by Group 1) |
| Records | All 609,311 requests (580,896 reads, 28,415 writes) over 6.89 days, from 2007-02-22 19:55 UTC to 2007-03-01 17:22 UTC (UTC times computed from the first-request FILETIME in Group 1's README) |
| Units in the input | Timestamp in seconds from the first request, Offset in bytes, Size in KiB, ResponseTime in ms (Group 1). We convert Size back to bytes for all address calculations |
| Our checks | No rows dropped. The file is time ordered, has one host and one disk, every Offset and Size is a multiple of 512 bytes, and all response times are positive. Group 1 kept 4 exactly repeated rows; we keep them too |

The traces were collected per volume with Event Tracing for Windows, below the file system cache [1]. So every request in the trace is one that the OS cache did not absorb.

### 1.2 Locality metrics (Task 4)

For two consecutive requests we measure the **jump distance**: how far the next request starts from where the previous one ended.

  `gap_i = Offset_i − (Offset_{i−1} + Size_{i−1})`

- **Sequential**: `gap = 0`. The next request continues right where the last one stopped.
- **Near-sequential**: `0 < |gap| ≤ 128 KiB`.
- **Random**: `|gap| > 128 KiB`.

We compute these shares on the full stream, and again on reads only and writes only.

**Spatial concentration.** We split the address space into 1 MiB regions and check what share of requests falls into the busiest 10 % and 1 % of the regions that were touched.

**Temporal locality.** We split the address space into 4 KiB blocks and count how many requests touch a block that an earlier request already touched. The reuse distance is how many requests ago that block was last used.

### 1.3 Scheduling simulation

We wrote FCFS, SSTF and LOOK in Python (`src/schedulers.py`). The unit tests use the textbook example from Silberschatz [3]: queue 98, 183, 37, 122, 14, 124, 65, 67 with the head at 53. They give FCFS = 640 and SSTF = 236, and LOOK = 208 when moving down first or 299 when moving up first.

The course asks us to state the assumptions behind any simulation, so here they are:

1. **The head position is a logical byte offset, not a physical cylinder.** The trace does not give the disk geometry, and the data volumes are RAID-5 arrays [1], so one logical address is spread over several disks.
2. Serving a request costs `|head − Offset|`. After that the head sits at `Offset + Size`, so a perfectly sequential request costs 0.
3. **Which requests can be reordered.** A scheduler can only reorder requests that are waiting at the same time. We use the trace's own timing for this. A request joins the current queue if it arrived before an earlier request in that queue had finished (arrival time + ResponseTime). The queue is capped at Q requests (Q = 4, 8, 16, 32, 64), and our main setting is **Q = 16**. A request that arrives when nothing is outstanding forms a queue of one, which no scheduler can reorder.
4. Queues are served in arrival order, and the head position carries over from one queue to the next. LOOK first serves every request at or above the head in ascending order and then turns around (or the reverse when moving down), and it keeps the direction it ended in for the next queue.
5. We report **mean logical movement per request**. We do not turn it into seek time.
6. To see how much the access pattern itself matters, we keep the same queues but **shuffle which addresses go where** (5 random shuffles, averaged). The timing and queue sizes stay the same; only the order of addresses changes.
7. For fairness we measure **push-back**: how many places later a request was served compared with when it arrived.

As a sensitivity check we also cut the stream into fixed groups of 16 requests, ignoring timing.

---

## 2. Results

### 2.1 Access patterns (trace-based observations)

| Metric | hm_1 |
|---|---|
| Sequential / near-sequential / random transitions | 1.7 % / 7.9 % / 90.5 % |
| Reads only | 1.7 % / 7.8 % / 90.4 % |
| Writes only | 1.0 % / 11.3 % / 87.7 % |
| Median jump distance | 28.8 MiB |
| Longest run of exactly sequential requests | 86 requests |
| 1 MiB regions touched (addresses used range over 25.4 GiB) | 316 |
| Share of requests in the busiest 10 % / 1 % of those regions | 85.4 % / 27.7 % |
| Distinct data touched (4 KiB blocks) | 202.7 MiB |
| Requests that touch a block already used before | 99.3 % |
| Distinct (Offset, Size) pairs | 10,386 |
| Median reuse distance | 167 requests |

*(Figures 1 to 4)*

**Finding 1: Almost nothing is sequential.** Only 1.7 % of transitions continue exactly where the previous request ended, and 90.5 % jump further than 128 KiB (Fig. 2, Fig. 3). Reads and writes are broadly similar, although writes have a few more near-sequential transitions (11.3 % vs 7.8 %). The median jump is 28.8 MiB, and the longest sequential run in the whole week is 86 requests.

**Finding 2: The jumps stay inside a very small area.** The addresses used range over 25.4 GiB, but requests only ever touch 316 regions of 1 MiB. The busiest 32 regions (10 %) take 85.4 % of all requests, and the busiest 4 regions take 27.7 % (Fig. 4). Fig. 1 shows the same thing: almost all traffic sits below 3 GiB, and during the busiest minute (29,518 requests, nearly all reads) it moves back and forth inside about 0.45 GiB.

**Finding 3: The same data is read again and again.** Over the week, 99.3 % of requests touch a 4 KiB block that had already been used, and the whole trace touches only 202.7 MiB of distinct data. The 609,311 requests use just 10,386 different (Offset, Size) pairs. That means each exact request repeats about 59 times on average. The repeats are not immediate: the median reuse distance is 167 requests.

### 2.2 Scheduling simulation (model output, not measurements)

**How much can be reordered.** Requests in hm_1 arrive in bursts. With the cap at 16, 97.8 % of requests share their queue with at least one other request, and a quarter of all queues (25.6 %) are full at 16. The bursts can be large: with the cap at 64, the median request sits in a queue of 22, and 2.9 % of queues reach the cap.

Mean logical movement per request at Q = 16 *(Fig. 6)*:

| Order | FCFS | SSTF | LOOK |
|---|---|---|---|
| Real | 138.7 MiB | 49.1 MiB (−64.6 %) | 51.7 MiB (−62.7 %) |
| Addresses shuffled | 220.4 MiB | 100.4 MiB (−54.4 %) | 102.0 MiB (−53.7 %) |

Reduction compared with FCFS at each queue cap, real order *(Fig. 5)*:

| Algorithm | Q=4 | Q=8 | Q=16 | Q=32 | Q=64 |
|---|---|---|---|---|---|
| SSTF | 36.7 % | 53.9 % | 64.6 % | 70.1 % | 72.1 % |
| LOOK | 33.0 % | 51.5 % | 62.7 % | 68.6 % | 70.7 % |

**Finding 4: The real order already has locality.** With FCFS, the real order moves 37.1 % less than the shuffled order (138.7 vs 220.4 MiB). The requests and queues are identical; only the order of addresses differs.

**Finding 5: Reordering helps more when the stream has locality, not less.** SSTF and LOOK cut 63 to 65 % of FCFS movement on the real stream, but only 54 % on the shuffled one. A likely reason, which we did not measure directly: a real burst reads from the same few hot regions (as in the busiest minute, Fig. 1), so sorting the queue puts those requests almost next to each other. With shuffled addresses, a queue holds requests from all over the disk, and sorting them saves less.

**Finding 6: Deeper queues help, but with diminishing returns.** The saving rises quickly from Q = 4 (33 to 37 %) to Q = 16 (63 to 65 %), then only reaches 71 to 72 % at Q = 64, even though many bursts are bigger than 16. For SSTF, each doubling of the cap adds less than the one before: +17.2, +10.7, +5.5 and +2.0 percentage points. SSTF and LOOK are never more than 3.7 percentage points apart.

**Fairness.** At Q = 16, SSTF and LOOK push a request back by at most 15 places (95th percentile: 9), while FCFS never pushes anything back. Push-back can never exceed Q − 1 in this model, so the model **cannot show SSTF starvation**. That is a limit of the model, not proof that SSTF is fair.

**Sensitivity check.** If we ignore timing and simply reorder every 16 consecutive requests, SSTF saves 76.4 % instead of 64.6 %. Reordering requests that were never waiting together overstates the benefit, which is why the main model uses the trace's timing.

### 2.3 Cross-group check: response time by access pattern (trace-based)

We joined our per-request labels with the ResponseTime column of Group 1's cleaned file on `row_id` (all 609,310 labelled requests, reads and writes together; script `src/cross_group_analysis.py`, output `results/cross_group_pattern_latency.csv`).

| Pattern | Requests | Share | Mean | P50 | P95 | P99 |
|---|---|---|---|---|---|---|
| Sequential | 10,131 | 1.7 % | 0.62 ms | 0.123 ms | 2.81 ms | 6.69 ms |
| Near-sequential | 47,844 | 7.9 % | 0.63 ms | 0.118 ms | 2.93 ms | 9.43 ms |
| Random | 551,335 | 90.5 % | 1.17 ms | 0.117 ms | 5.07 ms | 20.49 ms |

*(Figures 7 and 8)*

**Finding 7: Random access does not slow down the typical request, but it stretches the tail.** The median is about 0.12 ms for all three patterns. The difference appears at the high end: the P99 of random requests is 20.5 ms, about 3.1 times the 6.7 ms of sequential requests, and the mean is almost twice as high. This fits the picture from Finding 3 and Group 2: most requests are fast repeats, and the slow ones are the few that have to travel to a new location. Two cautions: the sequential group is small (10,131 requests), and reads and writes are combined here. Group 2's Figure 6 shows the same comparison split by operation type.

---

## 3. Discussion: what this means for the OS

- **Locality and caching.** hm_1 keeps reading a working set of about 200 MiB, and 99.3 % of requests reuse a block. A working set that small would normally fit in memory, but the trace was taken below the file system cache [1], so these repeated reads did reach the storage layer. Group 2's results suggest that many of them were still served from a cache further down. Reads to a start offset that had been seen before have a median response time of 0.116 ms, compared with 0.967 ms for the first read of an offset (576,606 vs 4,290 reads; from Group 2's first-access vs re-access table, which we recomputed and matched). A gap of about 8× is what we would expect if repeats hit a controller or disk cache instead of needing a mechanical seek. Response time alone cannot prove a cache hit, so we treat this as supporting evidence, not a measurement of the cache. Either way, the OS page cache did not absorb this traffic, and a larger or better-targeted cache higher up could remove much of it.
- **Readahead.** With only 1.7 % sequential transitions and a median request of 8 KiB (Group 1), sequential readahead has very little to work with here. Readahead would mostly fetch data that is not used next.
- **Queue depth and elevator algorithms.** A scheduler can only choose among requests that are waiting. With the cap at 16, a typical shared queue in hm_1 holds about 9 requests, and reordering cuts the movement by about two thirds. That matches the theory. Finding 6 adds a practical point: past a certain depth, more choice brings little extra saving.
- **SSTF vs LOOK.** SSTF always picks the closest request, which keeps movement low but can leave far-away requests waiting. LOOK sweeps in one direction, which in theory puts a limit on waiting [3]. In our results LOOK costs only a little extra movement (at most 3.7 points). Our model cannot show the waiting-time difference itself (see Fairness). This trade-off is why real kernels use sweep-based or deadline-based schedulers (for example Linux `mq-deadline`) rather than pure SSTF.
- **SSDs.** An SSD has no moving head, so the seek-distance argument goes away, and Linux often runs NVMe drives with the `none` scheduler. The locality results still matter there, because a hot set this small is what caching and tiering are built for.

### Limitations

1. Logical offsets are not physical positions, and the volumes are RAID arrays [1]. Our movement numbers are relative comparisons, not seek times.
2. The trace records requests after the original system's own caching and scheduling, so the "real order" is not the raw order in which the applications issued them.
3. Our queue model uses the recorded response times. Those times already include the original system's scheduling, so the queues are an approximation of what was really outstanding.
4. The model caps push-back at Q − 1 and cannot show starvation.
5. All findings describe one volume, hm_1, over one week. They do not describe the whole MSR Cambridge dataset.

### Links to the other groups

- Group 1 found that hm_1 is 95.3 % reads with a median size of 8 KiB. That fits Findings 1 to 3: small random reads into a small hot area.
- Group 2's first-access vs re-access comparison matches Finding 3 (see Discussion): re-accessed reads are about 8× faster at the median.
- For further joint analysis we export one label per request in `results/access_labels_hm_1.csv.gz`: `row_id` (row number in Group 1's cleaned file, from 0), `Type`, `gap_bytes` (signed jump from the previous request's end; empty for the first request), `pattern` (sequential / near-sequential / random), `block_reused` (touches a 4 KiB block used before) and `hot_region_top10` (falls in the busiest 10 % of 1 MiB regions). Section 2.3 uses this file; Group 2 uses it for the same comparison split by reads and writes.

---

## Figure captions

**Figure 1.** Logical offset (GiB) of every request in hm_1. Left: the whole trace over time (hours since the first request). Right: the busiest minute (29,518 requests), in seconds into that minute. Blue = reads, orange = writes.

**Figure 2.** Cumulative distribution of the jump distance between consecutive requests (bytes, log scale; exactly sequential requests, distance 0, are drawn at 1 byte). Grey lines mark 128 KiB, 1 MiB and 1 GiB.

**Figure 3.** Share of transitions that are sequential, near-sequential (≤ 128 KiB) or random, for the full stream and for reads only and writes only.

**Figure 4.** Cumulative share of requests (y) against the busiest share of the 316 touched 1 MiB regions (x). The diagonal is a perfectly even spread.

**Figure 5.** Simulation: mean logical movement per request (MiB) for FCFS, SSTF and LOOK as the queue cap grows from 4 to 64. Model output, not measured seek time.

**Figure 6.** Simulation at queue cap 16: mean logical movement per request (MiB) in the real order (solid) and with the same queues but shuffled addresses (hatched, mean of 5 shuffles).

**Figure 7.** Response time (ms, log scale) of all hm_1 requests by access pattern. Box = 25th to 75th percentile, orange line = median, whiskers = 5th and 95th percentile; points beyond the whiskers are not drawn.

**Figure 8.** P95 and P99 response time (ms) by access pattern, all hm_1 requests.

Image files: `results/figures/fig1_offset_vs_time.png` to `fig8_latency_p95_p99.png`.

## References

[1] D. Narayanan, A. Donnelly, A. Rowstron, "Write Off-Loading: Practical Power Management for Enterprise Storage," *Proc. 6th USENIX Conference on File and Storage Technologies (FAST '08)*, 2008.
[2] SNIA IOTTA Repository, "MSR Cambridge Traces," http://iotta.snia.org/traces/388
[3] A. Silberschatz, P. B. Galvin, G. Gagne, *Operating System Concepts*, 10th ed., Wiley, 2018, Ch. 11 (Mass-Storage Structure).
[4] cacheMon, "cache_dataset: MSR Cambridge Traces," https://github.com/cacheMon/cache_dataset
