"""Analyze the cleaned MSR Cambridge hm_1 I/O trace (seconds, KiB, ms)."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COLUMNS = ['Timestamp', 'Hostname', 'DiskNumber', 'Type', 'Offset', 'Size', 'ResponseTime']
TYPES = ['Read', 'Write']
COLORS = ['#2864A3', '#D97732']
WINDOW = 60


def save(fig, path):
    fig.savefig(path, dpi=160, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Path to hm_1_cleaned.csv')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent,
                        help='Directory for CSV, Markdown and figures')
    args = parser.parse_args()
    out = args.output
    figures = out / 'figures'
    figures.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.input)
    if list(df.columns) != COLUMNS or df.empty or df.isna().any().any():
        raise ValueError('Expected a nonempty cleaned CSV with the seven original columns and no missing values.')
    for c in ['Timestamp', 'DiskNumber', 'Offset', 'Size', 'ResponseTime']:
        df[c] = pd.to_numeric(df[c], errors='raise')
        if not np.isfinite(df[c]).all():
            raise ValueError(f'Nonfinite values in {c}')
    if (not df.Hostname.eq('hm').all() or not df.DiskNumber.eq(1).all()
        or not df.Type.isin(TYPES).all() or not all(t in set(df.Type) for t in TYPES)
        or df.Timestamp.iloc[0] != 0 or not df.Timestamp.is_monotonic_increasing
        or (df.Offset < 0).any() or (df.Size <= 0).any() or (df.ResponseTime < 0).any()):
        raise ValueError('Expected valid hm disk 1 cleaned data with sorted relative timestamps starting at zero.')
    # The cleaning step already converted Size to KiB and Timestamp to seconds.
    # Never convert these units a second time.
    groups = {'Total': df, **{t: df.loc[df.Type.eq(t)] for t in TYPES}}
    n = len(df)
    counts = df.Type.value_counts().reindex(TYPES)
    pct = counts / n * 100
    span = float(df.Timestamp.iloc[-1])
    seconds = np.floor(df.Timestamp.to_numpy()).astype('int64')
    duration = int(seconds[-1]) + 1  # cover all observed one-second bins, including idle bins
    if duration > 10_000_000:
        raise ValueError('Timestamp span is implausible for hm_1 in seconds; check units.')
    sec = {t: np.bincount(seconds[df.Type.eq(t).to_numpy()], minlength=duration) for t in TYPES}
    sec['Total'] = sec['Read'] + sec['Write']
    starts = np.arange(0, duration, WINDOW, dtype='int64')
    widths = np.minimum(WINDOW, duration - starts)
    timeline = pd.DataFrame({'Start_s': starts, 'End_s_exclusive': starts + widths, 'Window_s': widths})
    for t in ['Total', *TYPES]:
        timeline[f'{t}_count'] = np.add.reduceat(sec[t], starts)
        timeline[f'{t}_IOPS'] = timeline[f'{t}_count'] / widths
    timeline.to_csv(out / 'iops_60s.csv', index=False, float_format='%.8f')

    sizes = pd.crosstab(df.Size, df.Type).reindex(columns=TYPES, fill_value=0).sort_index()
    sizes.index.name = 'Size_KiB'
    sizes.columns.name = None
    sizes = sizes.rename(columns={t: f'{t}_count' for t in TYPES})
    sizes['Total_count'] = sizes.Read_count + sizes.Write_count
    for t in ['Total', *TYPES]:
        sizes[f'{t}_percent'] = sizes[f'{t}_count'] / len(groups[t]) * 100
    sizes.to_csv(out / 'request_size_distribution.csv', float_format='%.8f')
    mode = {t: float(sizes[f'{t}_count'].idxmax()) for t in groups}
    rows = []
    def metric(name, unit, vals):
        rows.append({'Metric': name, 'Unit': unit, **{t: vals.get(t, np.nan) for t in groups}})
    def each(fn):
        return {t: fn(t, g) for t, g in groups.items()}
    metric('request_count', 'requests', each(lambda t,g: len(g)))
    metric('request_share', '% of all requests', each(lambda t,g: len(g)/n*100))
    metric('mean_request_size', 'KiB', each(lambda t,g: g.Size.mean()))
    metric('median_request_size', 'KiB', each(lambda t,g: g.Size.median()))
    metric('min_request_size', 'KiB', each(lambda t,g: g.Size.min()))
    metric('max_request_size', 'KiB', each(lambda t,g: g.Size.max()))
    metric('p95_request_size', 'KiB', each(lambda t,g: g.Size.quantile(.95)))
    metric('most_common_request_size', 'KiB', mode)
    metric('most_common_request_size_share', '% within type', each(lambda t,g: g.Size.eq(mode[t]).mean()*100))
    metric('total_transfer_size', 'KiB', each(lambda t,g: g.Size.sum()))
    metric('transfer_share', '% of all KiB', each(lambda t,g: g.Size.sum()/df.Size.sum()*100))
    metric('trace_span', 's', {'Total': span})
    metric('observed_second_bins', 's', {'Total': duration})
    metric('mean_iops', 'requests/s', each(lambda t,g: sec[t].mean()))
    metric('peak_1s_iops', 'requests/s', each(lambda t,g: sec[t].max()))
    metric('peak_1s_start', 's', each(lambda t,g: sec[t].argmax()))
    metric('active_second_bins', 's', each(lambda t,g: np.count_nonzero(sec[t])))
    metric('idle_second_share', '% of second bins', each(lambda t,g: (sec[t]==0).mean()*100))
    metric('peak_60s_window_iops', 'requests/s', each(lambda t,g: timeline[f'{t}_IOPS'].max()))
    summary = pd.DataFrame(rows, columns=['Metric','Unit','Total','Read','Write'])
    summary.to_csv(out / 'analysis_summary.csv', index=False, float_format='%.8f')

    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.titleweight': 'bold', 'axes.labelcolor': '#233347',
                         'text.color': '#233347', 'xtick.color': '#233347', 'ytick.color': '#233347'})
    # Figure 1: use a bar chart so the small Write share remains legible.
    fig, ax = plt.subplots(figsize=(8.2, 4.7), layout='constrained')
    bars = ax.bar(TYPES, pct, color=COLORS, width=.48)
    ax.set(title='Read / Write operation ratio', ylabel='Share of requests (%)', ylim=(0,112))
    ax.bar_label(bars, labels=[f'{pct[t]:.2f}%\n({counts[t]:,})' for t in TYPES], padding=5)
    ax.text(.98,.95,f'hm_1 | n = {n:,}',transform=ax.transAxes,ha='right',va='top',fontsize=10)
    ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
    save(fig, figures / 'read_write_ratio.png')

    # Top 10 exact sizes by total request count; all remaining sizes combined as Other.
    top = sizes.sort_values(['Total_count'], ascending=False, kind='stable').head(10).index.sort_values()
    plot_sizes = sizes.loc[top, ['Read_count','Write_count','Total_count']].copy()
    plot_sizes.loc['Other'] = sizes.loc[~sizes.index.isin(top), ['Read_count','Write_count','Total_count']].sum()
    labels = [f'{x:g}' if isinstance(x,(float,int,np.number)) else x for x in plot_sizes.index]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10,5.2),layout='constrained')
    bars = ax.bar(x, plot_sizes.Total_count, color='#2864A3',width=.7)
    ax.set_yscale('log')
    ax.set(title='I/O request size distribution',ylabel='Number of requests (log scale)',xlabel='Exact request size (KiB)')
    ax.set_xticks(x,labels)
    ax.bar_label(bars, labels=[f'{v:,}' for v in plot_sizes.Total_count],padding=3,fontsize=9)
    ax.set_ylim(top=plot_sizes.Total_count.max()*2.2)
    ax.grid(axis='y',alpha=.2,which='major');ax.set_axisbelow(True)
    ax.text(.99,.98,'10 most frequent sizes + Other',transform=ax.transAxes,ha='right',va='top',fontsize=10)
    save(fig, figures / 'request_size_distribution.png')

    fig, ax = plt.subplots(figsize=(10.5,5),layout='constrained')
    time_days = timeline.Start_s/86400
    ax.plot(time_days,timeline.Total_IOPS,color='#2864A3',lw=.85)
    peak = int(timeline.Total_IOPS.idxmax())
    px,py = time_days.iloc[peak],timeline.Total_IOPS.iloc[peak]
    ax.scatter([px],[py],color='#D97732',s=26,zorder=4)
    ax.annotate(f'Peak {py:.2f}',(px,py),xytext=(-12,9),textcoords='offset points',ha='right',fontsize=10)
    ax.set(title='I/O operations per second over time',xlabel='Elapsed time (days)',ylabel='IOPS (60-second window average)',xlim=(0,duration/86400),ylim=(0,py*1.13))
    ax.grid(alpha=.2);ax.set_axisbelow(True)
    save(fig, figures / 'iops_over_time.png')

    fig, ax = plt.subplots(figsize=(10.5,5.2),layout='constrained')
    for i,t in enumerate(TYPES):
        ax.bar(x+(i-.5)*.38,plot_sizes[f'{t}_count']/counts[t]*100,width=.38,color=COLORS[i],label=t)
    ax.set(title='Read vs. Write request sizes',xlabel='Exact request size (KiB)',ylabel='Share within operation type (%)')
    ax.set_xticks(x,labels);ax.legend(frameon=False);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    save(fig, figures / 'read_write_size.png')

    top_size = mode['Total']
    top_pct = df.Size.eq(top_size).mean()*100
    idle_pct = (sec['Total']==0).mean()*100
    report = f'''# Group 1 — Week 2: I/O workload analysis

## Dataset and method

We analyzed all {n:,} records in `hm_1_cleaned.csv` (MSR Cambridge, host `hm`, logical disk 1). The trace spans {span:,.4f} seconds ({span/86400:.2f} days). Timestamp is relative seconds, Size is KiB and ResponseTime is milliseconds; these units were already converted during preprocessing. No additional sampling, filtering or duplicate removal was performed. The four exact repeated rows retained in preprocessing are included.

## Results

| Metric | Read | Write |
|---|---:|---:|
| Requests | {counts['Read']:,} | {counts['Write']:,} |
| Share of requests | {pct['Read']:.2f}% | {pct['Write']:.2f}% |
| Mean size (KiB) | {groups['Read'].Size.mean():.2f} | {groups['Write'].Size.mean():.2f} |
| Median size (KiB) | {groups['Read'].Size.median():g} | {groups['Write'].Size.median():g} |
| Most common size (KiB) | {mode['Read']:g} | {mode['Write']:g} |
| Max size (KiB) | {groups['Read'].Size.max():g} | {groups['Write'].Size.max():g} |

### 1. Read / Write ratio

![Read/write ratio](figures/read_write_ratio.png)

The trace is read-intensive: {pct['Read']:.2f}% of the requests are reads. Writes represent only {pct['Write']:.2f}% of the operations. The class imbalance should be considered in comparisons with the other groups.

### 2. Request size distribution

![Request sizes](figures/request_size_distribution.png)

The most common request size is {top_size:g} KiB, accounting for {top_pct:.2f}% of all requests. The chart shows the ten most frequent exact sizes and combines the rest under Other; the complete exact-size frequency table is in `request_size_distribution.csv`. The y-axis is logarithmic to show less frequent sizes.

### 3. IOPS over time

![IOPS over time](figures/iops_over_time.png)

Across {duration:,} one-second bins, the mean request issue rate is {sec['Total'].mean():.4f} IOPS, while the maximum one-second rate is {sec['Total'].max():,} IOPS. {np.count_nonzero(sec['Total']):,} bins contain at least one request; {idle_pct:.2f}% contain no recorded request issues. The peak plotted 60-second-window average is {py:.2f} IOPS. This indicates a bursty request arrival pattern rather than a steady workload.

IOPS counts request issue timestamps, not completion events or device utilization. Empty issue bins do not prove that the device was idle. Time bins are left-closed, right-open, relative to the first request. The final one-second bin is counted as a full second; the final 60-second group uses its actual number of included one-second bins ({widths[-1]} seconds). Zero-count bins are included in the averages.

### 4. Read / Write size comparison

![Read/write sizes](figures/read_write_size.png)

Both operation types have a median size of 8 KiB. Reads and writes use {mode['Read']:g} KiB and {mode['Write']:g} KiB most frequently, respectively. The mean write size ({groups['Write'].Size.mean():.2f} KiB) is higher than the mean read size ({groups['Read'].Size.mean():.2f} KiB). The figure normalizes the counts separately within Read and Write to avoid hiding the smaller write population.

## Conclusion and limitations

The selected volume shows read-heavy, mostly small-request and bursty traffic. For the latency and access-pattern groups, the operation mix and size distribution provide useful context when comparing results. These findings describe only `hm_1`, not the entire MSR Cambridge dataset; neither cache behavior, device saturation nor the cause of latency can be established from these workload metrics alone.

## Reference

D. Narayanan, A. Donnelly, and A. Rowstron, *Write Off-Loading: Practical Power Management for Enterprise Storage*, FAST 2008. [USENIX paper](https://www.usenix.org/legacy/event/fast08/tech/full_papers/narayanan/narayanan.pdf).
'''
    (out/'research_findings.md').write_text(report, encoding='utf-8')
    print(f'Analyzed {n:,} requests. All outputs saved to {out.resolve()}')

if __name__ == '__main__':
    main()
