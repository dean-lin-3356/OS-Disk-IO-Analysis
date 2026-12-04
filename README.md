# Operating Systems Final Project — Group 7

## Disk I/O and Storage Workload Analysis

**Topic 3 | Yuan Ze University | 2026**

This project investigates real-world disk I/O behavior using the MSR Cambridge block I/O traces.


 · [Project Website](https://dean-lin-3356.github.io/OS-Disk-IO-Analysis/?utm_source=chatgpt.com)
 
 · [Final Presentation](https://dean-lin-3356.github.io/OS-Disk-IO-Analysis/OS_Final_Presentation_ThankYou.html)
 
 · [Dataset Source](https://github.com/cacheMon/cache_dataset)

---

## 1. Research Motivation

Disk I/O performance plays an important role in operating system efficiency.

By analyzing real-world storage workloads, this project investigates how request characteristics, response time, access locality, caching, and disk scheduling are related.

## 2. Research Questions

- **RQ1 — Workload Analysis:** How do read and write operations differ in frequency, request size, and I/O intensity?
- **RQ2 — Response Time:** How are request size, I/O intensity, and repeated accesses associated with response time?
- **RQ3 — Access Patterns:** What locality patterns exist in the workload, and how can disk scheduling reduce logical movement?

## 3. Dataset

| Item | Description |
|---|---|
| Dataset | MSR Cambridge Block I/O Traces |
| Selected trace | hm_1 |
| Total requests | 609,311 |
| Read requests | 580,896 |
| Write requests | 28,415 |
| Trace duration | 6.89 days |
| Workload type | Read-intensive |
| Analysis language | Python |

### Data Source

- [MSR Cambridge Dataset Catalog](https://github.com/cacheMon/cache_dataset)
- [Original Dataset Archive](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr-cambridge1.tar)
- [Dataset Documentation](data/README.md)

### Standardized Data Units

| Field | Unit |
|---|---|
| Timestamp | Relative seconds |
| Type | Read / Write |
| Offset | Bytes |
| Size | KiB |
| ResponseTime | Milliseconds |

All analyses use the same cleaned hm_1 dataset to ensure consistency.

## 4. Repository Structure

```text
OS-Disk-IO-Analysis/
├── README.md
├── data/
│   └── README.md
├── group1/
│   ├── Data preprocessing
│   ├── Workload analysis
│   ├── Statistical results
│   └── figures/
├── group2/
│   ├── Response time analysis
│   ├── results/
│   └── docs/
├── group3/
│   ├── Locality analysis
│   ├── Scheduling simulation
│   ├── src/
│   ├── tests/
│   ├── results/
│   └── docs/
└── docs/
    ├── index.html
    ├── style.css
    ├── report-draft.md
    └── OS_Final_Presentation_ThankYou.html
```

## 5. Research Methodology

### 5.1 Dataset and Workload Analysis

- Data integrity verification
- Missing and abnormal value inspection
- Data preprocessing and unit conversion
- Read/write ratio analysis
- Request size distribution
- IOPS analysis

[View Workload Analysis](group1/)

### 5.2 Response Time Analysis

- Mean, P50, P95, and P99 latency
- Read/write latency comparison
- Response time distribution
- Request size versus latency
- I/O intensity versus latency
- First access versus re-access
- Access pattern versus latency

[View Response Time Analysis](group2/)

### 5.3 Storage Access Patterns

- Spatial locality
- Temporal locality
- Sequential and random access
- Hot-region concentration
- Block reuse analysis
- FCFS, SSTF, and LOOK simulation
- Real versus shuffled address comparison
- Cross-group latency analysis

[View Storage Access Analysis](group3/)

## 6. Key Research Findings

| Research Metric | Result |
|---|---:|
| Read ratio | 95.34% |
| Write ratio | 4.66% |
| Most common request size | 8 KiB |
| 8 KiB request share | 85.10% |
| Average IOPS | 1.023 |
| Peak one-second IOPS | 3,681 |
| Read P50 latency | 0.116 ms |
| Read P99 latency | 17.665 ms |
| Write P99 latency | 39.912 ms |
| Sequential transitions | 1.7% |
| Random transitions | 90.5% |
| Block reuse | 99.3% |
| Distinct data accessed | 202.7 MiB |
| Requests in the hottest 32 regions | 85.4% |
| SSTF movement reduction at Q = 16 | 64.6% |
| LOOK movement reduction at Q = 16 | 62.7% |

### Main Finding

**Random access does not necessarily mean poor locality.**

Although most transitions are random, requests repeatedly access a relatively small amount of data.

Frequent re-accesses and low typical latency are consistent with possible caching effects. Locality-aware scheduling also reduces logical movement in the simulation.

## 7. Research Figures

| Research Area | Figures | Location |
|---|---:|---|
| Workload Analysis | 4 | [Figures](group1/figures/) |
| Response Time Analysis | 6 | [Figures](group2/results/figures/) |
| Storage Access Patterns | 8 | [Figures](group3/results/figures/) |
| **Total** | **18** | |

All research figures are generated from the selected dataset using Python.

## 8. Operating System Discussion

The findings are related to several operating system concepts:

- **Caching:** Repeated access to hot data may improve storage performance.
- **Readahead:** Low sequentiality may limit the effectiveness of sequential readahead.
- **Disk Scheduling:** SSTF and LOOK reduce simulated logical movement compared with FCFS.
- **Queue Management:** Increasing queue depth provides diminishing additional benefits.

## 9. Research Limitations

- The dataset was collected in 2007 and may not represent modern SSD workloads.
- Only one logical storage volume was analyzed.
- Cache hits and misses are not directly recorded.
- Scheduling results represent simulated logical movement rather than measured physical seek time.
- Statistical correlation does not establish causation.

## 10. Reproducibility

Python is used for data preprocessing, statistical analysis, visualization, and scheduling simulation.

Main libraries:

- pandas
- NumPy
- Matplotlib
- pytest

For detailed dependencies, input files, and execution instructions, refer to the documentation in each analysis directory:

- [Dataset and Workload](group1/)
- [Response Time](group2/)
- [Locality and Scheduling](group3/)

## 11. Individual Contributions

The contributions are based on member-provided task lists for Groups 1–3 and a proposed summary of project integration. Presentation assignments for Group 2 are provisional because its submitted page numbers differ from the final 22-slide deck; the integration summary is also subject to confirmation.

| Member | Responsibility | Individual contribution | Presentation slides |
|---|---|---|---|
| 莊澤洋 | Dataset and preprocessing | Collected and selected the MSR Cambridge dataset; wrote preprocessing and cleaning code; standardized formats and units; created the data dictionary; checked data quality, integrity and anomalies; organized cleaned data and GitHub documentation. | 3–4 |
| 廖昌壘 | Workload analysis | Analyzed read/write ratios, request-size distributions, IOPS trends and burstiness; produced four workload figures; compiled statistics and read/write comparisons; drafted preliminary findings and conclusions; organized code, figures and GitHub documentation. | 5–8 |
| 詹富期 | Latency metrics and request size | Defined Mean, P50, P95 and P99 and comparison methods; wrote the data loader and validated cleaned data; developed shared statistical functions and chart styles; calculated read/write latency and distributions; analyzed size–latency Spearman correlations; produced Figs. 1–3 and Table 1; wrote read/write and request-size sections and README; consolidated limitations and reproducibility guidance. | 9–11 (proposed) |
| 余發宇 | Latency relationships and cross-group analysis | Designed 60-second windows and IOPS quartiles; analyzed intensity versus latency and first versus repeated access as an indirect caching indicator; joined Group 3 labels using row_id; calculated read/write latency by access pattern; produced Figs. 4–6 and Tables 2–4; wrote the discussion; independently checked numerical results against output tables. | 12–13 (proposed) |
| 柯予恩 | Locality and scheduling simulation | Designed RQ3 methods and simulation assumptions; wrote the loader and validated Group 1 data; implemented locality analysis, scheduling algorithms, control experiments and unit tests; produced Figs. 1–6 and result tables; exported per-request labels and integrated Group 2 results; proposed reproducibility standards; independently checked all numbers; wrote report sections and README. | 14–16 |
| 胡宇衡 | Cross-group validation and visualization | Reproduced the workflow locally; reported Windows encoding errors and proposed fixes; implemented row_id-based cross-group analysis; calculated latency statistics for three access patterns; produced Figs. 7–8; integrated the analysis into the main program. | 17–18 |
| 林鼎恩 | Project coordination and integration | Established and managed the GitHub repository and project structure; coordinated weekly work, shared trace selection and unit conventions; reviewed and integrated research results and OS discussion; prepared the 22-slide English presentation with original figures and speaker notes; maintained README and GitHub Pages; prepared opening and closing remarks. | 1–2, 19–22 (proposed) |


## 12. Project Deliverables

- [Dataset Documentation](data/README.md)
- [Workload Analysis](group1/)
- [Response Time Analysis](group2/)
- [Storage Access Analysis](group3/)
- [Report Website](https://dean-lin-3356.github.io/OS-Disk-IO-Analysis/)
- [Final Presentation — 22 Slides](https://dean-lin-3356.github.io/OS-Disk-IO-Analysis/OS_Final_Presentation_ThankYou.html)

## 13. References

1. Narayanan, D., Donnelly, A., and Rowstron, A. (2008). Write Off-Loading: Practical Power Management for Enterprise Storage. USENIX FAST.
2. [MSR Cambridge Dataset — cacheMon](https://github.com/cacheMon/cache_dataset)
3. Silberschatz, A., Galvin, P. B., and Gagne, G. Operating System Concepts.

## 14. Academic Integrity and AI Assistance

AI-assisted tools, including ChatGPT, were used to support documentation, research organization, presentation design, and technical review.

Project members are responsible for verifying the analysis, understanding the implementation, and explaining the research findings.

---

**Operating Systems Final Project — Group 7**

Yuan Ze University · 2026
