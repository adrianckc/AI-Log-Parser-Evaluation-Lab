# AI Log Parser Evaluation Lab｜AI 日誌解析驗證實驗室

**v0.1.0-rc.2 JVM 驗證** 以 [v0.1.0-rc.1](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/releases/tag/v0.1.0-rc.1) 為基礎。模型根據合成訓練資料提出欄位規格，程式按受限語法產生 regex，再以預先標註的資料驗證。通過的草稿只供人工覆核。

## Windows 與 Linux 實測

Java `Pattern` 同 Python `re.fullmatch` 喺 48 條 held-out 測試資料上嘅判斷完全一致，83 個原始擷取值亦全部相同。兩邊都匹配到 25 條，當中包括 **9 條負例**。例如 `999.0.2.1` 符合 IPv4 字串格式，但第一段超出 255。

| 驗收階段 | Java | Python |
| --- | ---: | ---: |
| Regex 匹配到嘅負例 | 9/32 | 9/32 |
| 語義驗證後誤收嘅負例 | 0/32 | 0/32 |
| 完全正確嘅正例 | 16/16 | 16/16 |
| 正確欄位 | 52/52 | 52/52 |

Java 語義驗證器係套件額外提供嘅程式。**未測試 QRadar DSM Editor，亦未接入真實 SIEM。**

[Windows／Linux 執行紀錄](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468) · [JVM 重現步驟](validation/jvm/README.md) · [逐項驗收標準](validation/jvm/ACCEPTANCE.md)

[隨機合成測試](validation/robustness/README.md) 會另外檢查 12,288 條生成資料、21 條長輸入同 3 個 Python 長度邊界。兩個平台各自量度 regex 執行時間，結果同原有 held-out 數字分開呈報。

## 原有模型評估

測試涵蓋 4 個支援案例同 1 個不支援案例。兩輪模型輸出使用同一批 48 條受支援嘅 held-out 資料，合計 104/104 欄位正確、語義驗證後 0/64 負例誤收、2/2 次正確拒絕提出不支援嘅規格。人工 baseline 同樣準確，未能證明模型較好。

## 離線執行 Python 測試

由 repo 根目錄執行以下指令。需要 Python 3.12 或以上，重播已儲存嘅回應毋須啟動模型。

```sh
python -W error -m unittest discover -s tests -v
python -m log_parser_lab --output new-baseline.json
python -m log_parser_lab.replay model-results-final.json
python -m log_parser_lab.gui
```

[英文說明](README.md) · [完整驗收紀錄](docs/VALIDATION.md) · [Apache-2.0](LICENSE)
