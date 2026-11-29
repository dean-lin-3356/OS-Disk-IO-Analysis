# Group 2 - Response Time Analysis

## Responsibilities

- Read/Write latency comparison
- Mean, P50, P95 and P99 latency
- Response time distribution
- Request size vs. response time
- I/O intensity vs. response time

## Week 2 Deliverables

- [x] Latency analysis script (`latency_analysis.py`)
- [x] Latency statistics (`results_hm_0/latency_statistics.csv`)
- [x] Read/Write latency comparison (`results_hm_0/rw_comparison.csv`)
- [x] Preliminary figures (`results_hm_0/fig1` – `fig4`)
- [x] Preliminary findings (見下方)

> ⚠️ 目前結果使用 **hm_0** 作為暫定 trace。第一組尚未公告正式選用的 trace，
> 確定後只需重新執行一次指令即可更新全部結果。

## 檔案說明

| 檔案 | 說明 |
|---|---|
| `latency_analysis.py` | 回應時間分析主程式（統計、分布、Size/強度關係、圖表、報告） |
| `get_trace.py` | 只下載單一 MSR trace CSV（不必下載 5.4 GB 的完整壓縮檔） |
| `results_hm_0/` | hm_0 的分析結果：CSV 統計表、PNG 圖表、`group2_results.md` |

## 如何重現

需求套件：`pandas`, `numpy`, `matplotlib`（Python 3.9+）

```bash
# 1. 下載 trace（約 200 MB，存到 data/raw/，此資料夾不需上傳 GitHub）
python group2/get_trace.py hm_0

# 2. 執行分析（約 15 秒）
python group2/latency_analysis.py data/raw/hm_0.csv --format msr --window 60 --outdir group2/results_hm_0

# 只想測試流程（合成資料，不是實驗結果）
python group2/latency_analysis.py --demo --outdir group2/results_demo
```

## Response Time 定義與單位

- MSR trace 的 `ResponseTime` 欄位 = I/O 從發出到完成的時間，單位為 Windows filetime（100 ns）。
- 本組一律換算為 **ms**：`latency_ms = ResponseTime × 0.0001`。
- `Timestamp` 同為 100 ns 單位，換算為從 trace 開始起算的秒數。
- I/O Intensity = 每 60 秒時間窗內的請求數 ÷ 60（IOPS）；最後一個不完整的時間窗不納入。
- 百分位數使用 numpy 預設的線性內插法。

## 資料概況（hm_0）

- 來源：MSR Cambridge，主機 `hm`（Hardware Monitoring）磁碟 0，連續約 7 天（168 小時）
- 請求數：3,993,316 筆，無缺失值、無無效延遲、皆為 Read/Write
- Read 1,417,748 筆（35.5%）、Write 2,575,568 筆（64.5%）

## 初步結果

### 1. 整體延遲統計（ms）

| | 筆數 | Mean | P50 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|
| All | 3,993,316 | 1.386 | 0.138 | 6.167 | 15.030 | 1,788.7 |
| Read | 1,417,748 | 2.886 | 0.380 | 9.366 | 21.647 | 1,742.5 |
| Write | 2,575,568 | 0.560 | 0.121 | 0.406 | 7.274 | 1,788.7 |

![Read vs Write](results_hm_0/fig1_rw_comparison.png)

### 2. 回應時間分布

| 區間 | Read | Write |
|---|---:|---:|
| < 0.1 ms | 27.3% | 35.1% |
| 0.1–1 ms | 31.6% | 62.4% |
| 1–10 ms | 36.6% | 1.9% |
| 10–100 ms | 4.4% | 0.6% |
| ≥ 100 ms | 0.10% | 0.05% |

![Distribution](results_hm_0/fig2_distribution.png)

### 3. Request Size vs Response Time

![Size vs latency](results_hm_0/fig3_size_vs_latency.png)

（少於 100 筆的分組不畫，例如 Write 64K 以上只有 8 筆）

### 4. I/O Intensity vs Response Time

| IOPS 等級（60 s 時間窗四分位） | 平均 IOPS | 時間窗平均延遲中位數 | 時間窗 P95 中位數 |
|---|---:|---:|---:|
| Level 1（最低） | 2.2 | 0.148 ms | 0.303 ms |
| Level 2 | 2.8 | 0.176 ms | 0.304 ms |
| Level 3 | 4.3 | 0.209 ms | 0.311 ms |
| Level 4（最高） | 17.3 | 0.311 ms | 0.424 ms |

![Intensity vs latency](results_hm_0/fig4_intensity_vs_latency.png)

## 初步研究發現

1. **Write 比 Read 快很多。** Read 平均延遲是 Write 的 5.2 倍，P95 更差到 23 倍
   （9.37 ms vs 0.41 ms）。
2. **Read 延遲呈雙峰分布。** 約 59% 的 Read 在 1 ms 內完成，另外約 41% 落在 1–100 ms，
   峰值約 3–5 ms。Write 則有 97% 在 1 ms 內完成。
3. **長尾明顯。** 整體 P99/P50 ≈ 109 倍，Mean/P50 ≈ 10 倍，所以平均值不能代表一般請求，
   報告應以百分位數為主。
4. **Request Size 越大延遲越高（中度正相關）。** Spearman ρ：Read 0.454、Write 0.437。
   Read 中位數從 ≤4K 的 0.30 ms 增加到 >128K 的 8.99 ms。
   Write 在 32–64K 出現明顯尾端（P99 62.6 ms）。
5. **I/O 強度與延遲只有弱到中度相關。** 以 60 秒時間窗計算，IOPS 與平均延遲的
   ρ = 0.371，與 P95 的 ρ = 0.280。hm_0 的負載很輕（IOPS 中位數約 3），
   所以排隊效應不明顯。

> 相關係數只代表關聯，不代表因果。

## 與作業系統理論的連結（初步解釋，待第三週驗證）

- **量測位置**：MSR trace 在 Windows 檔案系統快取「之下」的區塊裝置層記錄，
  所以 OS buffer cache 命中的請求不會出現在 trace 中。這裡看到的快取效果來自
  RAID 控制器或磁碟本身的快取。
- **Write-back cache**：Write 寫入控制器的寫入快取（write-back）後就回報完成，
  不必等實際寫到碟片，所以延遲穩定在 0.1–0.4 ms。
- **Cache hit vs miss**：Read 的雙峰分布符合「控制器/磁碟快取命中（< 1 ms）」與
  「未命中、需要實際讀取機械硬碟（尋道 + 旋轉延遲，數 ms）」兩種情況。3–5 ms 的峰值和 2007 年代
  企業級硬碟的平均存取時間相近。
- **傳輸時間**：較大的請求需要較長的資料傳輸時間，所以延遲隨 Size 上升。
  Read 32–64K 的中位數反而較低（0.83 ms），推測與循序讀取的 read-ahead（預讀）命中有關，
  可與第三組的循序存取比例交叉驗證。
- **排隊理論**：延遲會隨利用率上升，但 hm_0 大部分時間負載很低，磁碟未飽和，
  所以 IOPS 對延遲的影響有限。可再挑一個高負載 trace（如 prxy_0、src1_0）比較。

## 待辦 / 限制

- [ ] 等第一組確認正式 trace 後重新執行（目前為暫定的 hm_0）
- [ ] 與第一組確認欄位命名與單位一致（本組延遲用 ms、時間用 s、大小用 bytes）
- [ ] 加入第二個高負載 trace 做對照，驗證 IOPS 與延遲的關係
- 限制：Response time 是在 Windows 區塊裝置層量測的，包含裝置排隊時間，但不含上層檔案系統快取命中的請求
- 限制：trace 為 2007 年的機械硬碟環境，數值不能直接套用到現代 SSD
