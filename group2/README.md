# Group 2 - Response Time Analysis

## Responsibilities

- Read/Write latency comparison
- Mean, P50, P95 and P99 latency
- Response time distribution
- Request size vs. response time
- I/O intensity vs. response time

## Week 2 Deliverables

- [x] Latency analysis script (`latency_analysis.py`)
- [x] Latency statistics (`results_hm_1/latency_statistics.csv`)
- [x] Read/Write latency comparison (`results_hm_1/rw_comparison.csv`)
- [x] Preliminary figures (`results_hm_1/fig1` – `fig5`)
- [x] Preliminary findings (見下方)

## 檔案說明

| 檔案 | 說明 |
|---|---|
| `latency_analysis.py` | 回應時間分析主程式（統計、分布、Size/強度關係、首次/重複存取、圖表、報告） |
| `get_trace.py` | 只下載單一 MSR trace CSV（不必下載 5.4 GB 的完整壓縮檔） |
| `results_hm_1/` | hm_1 的分析結果：CSV 統計表、PNG 圖表、`group2_results.md`（程式自動產生） |

## 如何重現

需求套件：`pandas`, `numpy`, `matplotlib`（Python 3.9+）

```bash
# 1. 下載 trace（約 30 MB，存到 data/raw/hm_1.csv，原始資料不上傳 GitHub）
python group2/get_trace.py hm_1

# 2. 執行分析（約 5 秒）
python group2/latency_analysis.py data/raw/hm_1.csv --format msr --window 60 --outdir group2/results_hm_1
```

`get_trace.py` 下載的 `hm_1.csv` 共 609,311 筆，與官方 `hm_1.csv.gz` 的筆數相同。

## Response Time 定義與單位

- MSR trace 的 `ResponseTime` = I/O 從發出到完成的時間，單位為 Windows filetime（100 ns）。
- 本組一律換算為 **ms**：`latency_ms = ResponseTime × 0.0001`。
- `Timestamp` 同為 100 ns 單位，換算為從 trace 開始起算的秒數。
- **I/O Intensity**：每 60 秒時間窗的請求數 ÷ 60（IOPS）。沒有任何請求的時間窗不納入統計；
  最後一個不完整的時間窗也不納入。
- **首次 / 重複存取**：依時間排序，若某請求的起始位址（Offset）先前出現過（讀或寫皆算），
  即為「重複存取」，否則為「首次存取」。
- 百分位數使用 numpy 預設的線性內插法。

## 資料概況（hm_1）

- 來源：MSR Cambridge，主機 `hm`（Hardware Monitoring）的磁碟 1，記錄約 165 小時（約 7 天）
- 請求數：609,311 筆，無缺失值、無無效延遲，全部為 Read/Write
- **以讀取為主**：Read 580,896 筆（95.3%），Write 28,415 筆（4.7%）
- 請求大小高度集中：8 KiB 占 85.1%，64 KiB 占 10.0%
- 負載很輕且斷斷續續：約 9,900 分鐘中只有 2,309 分鐘有 I/O，有 I/O 的分鐘 IOPS 中位數僅 1.7

## 初步結果

### 1. 整體延遲統計（ms）

| | 筆數 | Mean | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|
| All | 609,311 | 1.122 | 0.117 | 4.904 | 18.967 | 533.5 |
| Read | 580,896 | 1.094 | 0.116 | 4.910 | 17.665 | 533.5 |
| Write | 28,415 | 1.698 | 0.204 | 4.045 | 39.912 | 210.0 |

![Read vs Write](results_hm_1/fig1_rw_comparison.png)

**圖 1：Read 與 Write 的延遲統計比較（ms）。** 兩者的中位數都在 0.2 ms 以下，差距主要出現在尾端：
Write 的 P99（39.9 ms）是 Read（17.7 ms）的 2.3 倍。

### 2. 回應時間分布

| 區間 | Read | Write |
|---|---:|---:|
| < 0.1 ms | 0.02% | 1.4% |
| 0.1–1 ms | 87.4% | 84.1% |
| 1–10 ms | 10.4% | 10.9% |
| 10–100 ms | 2.2% | 3.5% |
| ≥ 100 ms | 0.005% | 0.09% |

![Distribution](results_hm_1/fig2_distribution.png)

**圖 2：Read / Write 延遲的分布（左）與累積分布 CDF（右），x 軸為對數刻度（ms）。**
約 87% 的請求在 1 ms 內完成，但仍有一條延伸到數百 ms 的長尾；虛線標出 P50、P95、P99。

### 3. Request Size vs Response Time

![Size vs latency](results_hm_1/fig3_size_vs_latency.png)

**圖 3：不同請求大小（KiB）的 P50 / P95 / P99 延遲（ms）。** 少於 100 筆的分組不畫。
Read 的延遲隨大小明顯上升；Write 在 32–64 KiB 出現特別高的尾端延遲。

### 4. I/O Intensity vs Response Time

| IOPS 等級（60 s 時間窗四分位） | 平均 IOPS | 時間窗平均延遲中位數 | 時間窗 P95 中位數 |
|---|---:|---:|---:|
| Level 1（最低） | 0.08 | 5.708 ms | 10.447 ms |
| Level 2 | 0.76 | 3.206 ms | 10.120 ms |
| Level 3 | 2.62 | 0.404 ms | 0.659 ms |
| Level 4（最高） | 14.22 | 0.397 ms | 0.693 ms |

![Intensity vs latency](results_hm_1/fig4_intensity_vs_latency.png)

**圖 4：每 60 秒時間窗的 IOPS 與平均延遲。** 左上為 IOPS 隨時間變化（小時），左下為平均延遲隨時間變化
（空白處表示該分鐘沒有 I/O），右為兩者的散布圖（x 軸對數刻度）。低 IOPS 的時間窗反而延遲較高。

### 5. 首次存取 vs 重複存取（快取效果的間接指標）

| | 首次存取 筆數 | 首次 P50 | 重複存取 筆數 | 重複 P50 |
|---|---:|---:|---:|---:|
| Read | 4,290 | 0.967 ms | 576,606 | 0.116 ms |
| Write | 2,987 | 0.445 ms | 25,428 | 0.195 ms |

![First vs re-access](results_hm_1/fig5_first_vs_reaccess.png)

**圖 5：同一起始位址「第一次被存取」與「再次被存取」的 P50 / P95 / P99 延遲（ms，對數刻度）。**
重複存取的延遲在所有百分位數都明顯較低。

## 初步研究發現

1. **Read 與 Write 的典型延遲相近，差在尾端。** P50 分別為 0.116 ms 與 0.204 ms，
   但 Write 的 P99 是 Read 的 2.3 倍（39.9 vs 17.7 ms）。
2. **長尾明顯。** 整體 P99/P50 ≈ 162 倍，Mean/P50 ≈ 9.6 倍，所以平均值不能代表一般請求，
   報告應以百分位數為主。
3. **Request Size 越大延遲越高。** Spearman ρ：Read 0.492（中度）、Write 0.562（強）。
   Read 中位數從 8 KiB 附近的 0.11 ms 上升到 >128 KiB 的 14.8 ms。
4. **I/O 強度與延遲呈負相關（反直覺）。** 以 60 秒時間窗計算，IOPS 與平均延遲的 ρ = −0.551，
   與 P95 的 ρ = −0.443。最閒的時間窗 P95 約 10.4 ms，最忙的只有約 0.7 ms。
5. **工作集極小、重複存取極多。** 99.3% 的 Read 讀的是之前出現過的位址，58 萬次讀取只涉及
   5,228 個不同位址。重複存取的 Read 中位數（0.116 ms）比首次存取（0.967 ms）快 8.4 倍。

> 相關係數只代表關聯，不代表因果。trace 本身不記錄快取是否命中，「重複存取」只是間接指標。

## 與作業系統理論的連結（初步解釋，待第三週驗證）

- **量測位置**：MSR trace 在 Windows 檔案系統快取「之下」的區塊裝置層記錄，所以 OS page cache
  命中的請求不會出現在 trace 中。這裡看到的快取效果來自 RAID 控制器或磁碟本身的快取。
- **快取與時間局部性**：hm_1 反覆讀取一小群熱點位址（發現 5）。0.1 ms 級的延遲遠低於機械硬碟
  的尋道加旋轉時間（數 ms），符合快取命中；首次存取約 1 ms 以上，較接近實際碰到碟片的情況。
- **為什麼越忙越快**：一個可能的解釋是高 IOPS 的時間窗主要由反覆讀取熱點資料構成，命中率高；
  低 IOPS 的時間窗則多是零星、較可能未命中的請求，每一筆都要等碟片。這與一般「負載越高、
  排隊越久」的排隊理論相反，代表 hm_1 的磁碟從未接近飽和，延遲由**快取命中率**主導，
  而不是由排隊主導。此解釋仍需按 IOPS 等級計算重複存取比例來驗證。
- **傳輸時間**：較大的請求需要較長的資料傳輸時間，且較不容易整筆命中快取，所以延遲隨大小上升。
- **Write 的尾端**：Write 只占 4.7%，但 P99 較高。寫入快取滿了或需要回寫到碟片時，
  寫入必須等待實際的磁碟操作，造成偶發的高延遲。

## 待辦 / 限制

- [ ] 依 IOPS 等級計算重複存取比例，驗證「越忙越快」的解釋
- [ ] 與第三組的時間局部性結果（block reuse ratio）交叉比對
- [ ] 與第一組確認欄位命名與單位一致（本組延遲用 ms、時間用 s、大小用 bytes）
- 限制：Response time 在 Windows 區塊裝置層量測，包含裝置排隊時間，但不含上層檔案系統快取命中的請求
- 限制：「重複存取」以相同起始位址判斷，不考慮部分重疊的請求
- 限制：trace 為 2007 年的機械硬碟環境，數值不能直接套用到現代 SSD
