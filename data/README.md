# Dataset

## 1. Data Source（資料來源）

本專題使用 MSR Cambridge Block I/O Traces，
分析真實儲存系統的磁碟 I/O 行為與工作負載特性。

- Dataset: MSR Cambridge Block I/O Traces
- Source: [cacheMon/cache_dataset](https://github.com/cacheMon/cache_dataset)
- Format: Plain Text (CSV)
- Archive: msr-cambridge1.tar

### Download Link（下載網址）

[Download MSR Cambridge Traces](https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2008_msr/msr-cambridge1.tar)

## 2. Selected Traces（選定資料集）

本專題預計選擇兩種不同的伺服器工作負載進行比較。

| Trace | Workload | Status |
|---|---|---|
| prn_0 | Print Server | Pending verification |
| web_0 | Web Server | Pending verification |

實際使用的檔案名稱及資料筆數，
將於第一組完成下載與資料檢查後更新。

## 3. Data Fields（資料欄位）

| Field | Description | Original Unit |
|---|---|---|
| Timestamp | I/O 請求時間 | 100 ns |
| Hostname | 主機名稱 | - |
| DiskNumber | 磁碟識別編號 | - |
| Type | Read / Write 操作類型 | - |
| Offset | 磁碟存取起始位置 | Bytes |
| Size | I/O 請求資料大小 | Bytes |
| ResponseTime | I/O 請求回應時間 | 100 ns |

以上為 MSR Cambridge 原始資料的預期欄位，
實際格式須於下載解壓縮後確認。

## 4. Data Standardization（資料標準化）

所有組別必須使用相同的欄位名稱及資料單位。

| Field | Standard Unit |
|---|---|
| Timestamp | Seconds (s) |
| Hostname | String |
| DiskNumber | Integer |
| Type | Read / Write |
| Offset | Bytes |
| Size | Bytes |
| ResponseTime | Milliseconds (ms) |

### Unit Conversion

- Timestamp (s) = (Timestamp - First Timestamp) / 10^7
- ResponseTime (ms) = ResponseTime / 10^4
- Offset: 保留原始 Bytes 單位
- Size: 保留原始 Bytes 單位

Timestamp 以各 Trace 的第一筆時間為基準，
轉換為相對時間。

## 5. Data Quality Check（資料品質檢查）

- [ ] 確認原始資料格式
- [ ] 確認資料筆數
- [ ] 檢查缺失值
- [ ] 檢查無效的 Read / Write 類型
- [ ] 檢查負數 Offset
- [ ] 檢查無效的 Request Size
- [ ] 檢查負數 ResponseTime
- [ ] 檢查時間排序
- [ ] 檢查重複資料並確認是否為有效請求
- [ ] 完成資料單位轉換
- [ ] 驗證清理後的資料

所有清理規則及刪除筆數均須記錄。
不得任意刪除有效的高延遲或重複存取資料。

## 6. Directory Structure（資料夾架構）

```text
data/
├── README.md
├── raw/
│   ├── prn_0.csv
│   └── web_0.csv
├── processed/
│   ├── prn_0_cleaned.csv
│   └── web_0_cleaned.csv
└── preprocess.py
```

以上為預計建立的資料夾架構。

大型資料檔案不直接上傳至 GitHub，
改為提供下載來源及資料處理程式。

## 7. Responsibilities（各組職責）

| Group | Responsibility |
|---|---|
| Group 1 | Dataset preparation and Read/Write analysis |
| Group 2 | Response Time and latency analysis |
| Group 3 | Locality and Disk Scheduling analysis |
| Member 7 | Project management and result integration |

## 8. Data Sharing（資料共享規範）

- 所有組別使用相同的兩份資料集。
- 所有組別使用相同的資料清理版本。
- 不得自行修改共用資料的欄位及單位。
- 各組分析結果存放於各自的工作資料夾。
- 不同磁碟的 Offset 不得直接混合分析。
- 資料清理及分析過程必須可以重現。

## 9. Reproducibility（資料重現方式）

1. 從官方來源下載 msr-cambridge1.tar。
2. 解壓縮並確認所需 Trace 檔案。
3. 使用 preprocess.py 進行資料清理。
4. 將清理後的資料存放於 processed/。
5. 各組使用清理後的共用資料進行分析。

實際執行指令將於第一組完成程式後補充。

## 10. Current Progress（目前進度）

- [x] 確認資料來源
- [x] 建立資料下載連結
- [x] 規劃資料欄位及統一單位
- [x] 建立資料共享規範
- [ ] 確認兩份 Trace 檔案
- [ ] 完成資料下載與解壓縮
- [ ] 完成資料清理程式
- [ ] 完成資料品質檢查
- [ ] 交付各組共用資料

Current Stage: Week 2 - Dataset Preparation
