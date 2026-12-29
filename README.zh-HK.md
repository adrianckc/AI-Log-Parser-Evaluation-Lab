# AI Log Parser Evaluation Lab｜AI 日誌解析驗證實驗室

**v0.1.0-rc.1 公開候選版（Apache-2.0）。** 本地 AI 提出資料式 parser specification，受限 grammar、語義檢查、預先獨立標註的合成 holdout 驗證，再作人工覆核。不執行任意模型 regex 或部署到 SIEM。

合成測試包括 4 種支援格式、1 種不支援情況；48 個獨特 holdout。最終本地模型兩輪結果為 104/104 正確欄位、0/64 負例誤匹配、2/2 abstentions。人工 baseline 在相同小型測試同樣準確，未證明模型優於人工。

```
python -W error -m unittest discover -s tests -v
python -m log_parser_lab --output new-baseline.json
python -m log_parser_lab.replay model-results-final.json
python -m log_parser_lab.gui
```

離線 replay 不需要模型。可選模型 runner 只在本地已安裝的指定模型及明確操作下執行；無下載、無雲端；不分發模型權重。Java-style lexical regex draft 未在 Java 或 IBM DSM Editor 實測，亦未接入實際 QRadar。原始私人資料及工具不公開。

[英文說明](README.md) · [驗收結果](docs/VALIDATION.md)
