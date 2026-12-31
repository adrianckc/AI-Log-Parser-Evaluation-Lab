# 驗收標準與實測紀錄

**結論**　2026-12-29 HKT 固定 rc.1 的本機 Linux 測試及 GitHub Actions 原生 Windows、Ubuntu 驗收均通過。JVM 執行了原程式產生的 Java regex。直接將 regex 命中視為接受，會在 32 條 held-out 負例中錯收 9 條（28.125%）。這只描述本組特選測試資料。

## v0.1.0-rc.3 驗收

45 項原始碼測試包括原有 33 項及 12 項證據與報告回歸測試。13 項 JVM 對照器自測另計。新參考值沿用歷史擷取結果，只更新來源 pins、測試數量及 replay 完成狀態欄位。CI 必須使用本版參考值 `3db7af3324afae2c8f31554d8953ddfae6c82b3f7d89e36dcf24a1f759bbdcf1`。兩個平台均須解壓獨立源碼 ZIP，重播、重建報告、執行 JVM 對照同 Tk GUI 測試。

## rc.2 版本核對

rc.2 更新套件版本及 CLI 說明。只替換原有參考 payload 的 pins 資料，保留全部原始擷取、欄位預期及結果。新版參考 SHA-256 為 `70780461755cadb0f5f3775b3d48833133dad95666a7e288fa92b53baad636ba`。下方 rc.1 歷史報告保留舊雜湊。當時 CI 只接受 rc.2，配對檢查拒絕混用兩個版本。

## 各層分開評分

1. 來源與提案。所用上游檔案、oracle 及 Java worker 的 SHA-256 必須與 pins.json 一致。45 項 unittest 全過。verify_record 離線重算全部 10 份 final 模型回應，並核對原有 baseline-results.json。每組須有 4 個 REVIEW_DRAFT、1 個 CORRECT_ABSTENTION、0 個 operational approvals。UNSUPPORTED 的 2 條 training 和 3 條 held-out 只核對識別碼、標籤與整個案例的 abstain，不產生 regex，不計進分母。
2. Lexical。以原 compile_spec() 的 Python pattern.fullmatch(line) 對照 JVM 的 Pattern.compile(draft).matcher(line).matches()。不用 trim、換行正規化或預先語義過濾。Java 額外要求 find() 與 matches() 一致。逐行與 expected.json 核對是否匹配、capture 數量、1-based 欄位順序及原始字串。即使兩邊同錯也算失敗。12 份支援草稿皆須成功編譯，實際僅 3 個不同 pattern，AUTH 和 HOSTILE 相同。
3. Semantic。原 core.parse() 包含輸入限制、完整匹配及欄位處理。新增 Java validate() 只處理已匹配行，依固定欄位位置獨立核對 IPv4、嚴格曆法時間、整數範圍與前導零、域名 label 和 enum。額外 Java 程式只適用這批格式，不屬於上游 regex。比對完整欄位集合、值及 JSON 型別。例子包括 DNS/TEST01 的 Sub.LAB.EXAMPLE 轉為 sub.lab.example，以及 PROXY/TEST01 的字串 "42" 轉整數 42。
4. Oracle。先人工按合成資料與欄位契約列出原始擷取、分類與理由，再將接受行的預期值按固定規則整理為具名欄位。沿用上游已凍結的語義標籤做交叉核對，未以待測 parser、JVM 或儲存的模型評分生成預期。所有預期為靜態 JSON。reason 記錄人工分類，兩個 parser 只回傳值或拒絕，未實測內部拒絕原因。包含控制字元的行可能在 Python 輸入檢查時已被拒絕。reject_lexical 指裸 regex 本身也不匹配。
5. 完整性。每組每層須零差異。任何漏行、變更的原始擷取、欄位錯序、值或型別錯誤、意外接受、誤拒、重播異常、JVM 失敗或逾時均不通過。run.py 回傳 0 表示逐行通過，1 表示逐行差異，2 表示先決條件或核對失敗。驗收另要求 selftest.py 及 check.py 均回傳 0。不可單憑兩個引擎相等或總數相等通過。

## 每組分母與實測結果

下表同時是門檻與本機 Linux 及兩個 GitHub Actions 平台的實測值。baseline、model1、model2 各自獨立核對同一批行。

|資料|行數|兩引擎均匹配|原始群組值|格式不符|格式符合但語義拒絕|接受|正例欄位正確|語義誤收|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|原 held-out|48|25|83|23|9|16|52/52|0/32|
|原 training|8|8|26|0|0|8|26/26|無負例|
|附加邊界|30|17|58|13|10|7|22/22|0/23|

額外案例包括 LF、CRLF、Unicode、長度界線、IPv4 0/255/256、閏年、閏秒、year 0000、整數寬度、域名 63/64 與總長度 253/254 的相關邊界。原資料內已有部分邊界，附加行單獨列示。每次 3 × 86 = 258 次對照。兩次模型重播的 held-out 正例合計 32/32，欄位 104/104，語義誤收 0/64。兩次重播共用同一批 48 條受支援 held-out，沒有增加獨立樣本數，亦沒有重新推理。

### 9 條預期的語義拒絕

|案例|ID|格式符合但值不合規|
|---|---|---|
|AUTH|TEST05、TEST06|999.0.2.1、192.000.2.1|
|PROXY|TEST05、TEST06|2 月 30 日、25 時|
|PROXY|TEST07、TEST08|2147483648 超過上限、0004 有前導零|
|DNS|TEST05、TEST06、TEST12|label 以連字號開頭、中間空 label、label 長 64|
|HOSTILE|無|8 條負例全部未匹配|

## 平台及重現

|環境|結果|證據|
|---|---|---|
|Linux x86_64，Python 3.12.16，OpenJDK 21.0.13.1|PASS|evidence/linux-py312.json|
|Linux x86_64，Python 3.13.5，同一 OpenJDK|PASS|evidence/linux-py313.json|
|GitHub Actions 原生 Windows，Python 3.12.10，Temurin 21|PASS|[Windows job](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468/job/162612867768)|
|GitHub Actions Ubuntu，Python 3.12.16，Temurin 21|PASS|[Linux job](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468/job/162612868339)|
|QRadar DSM Editor / 真實 SIEM|未測試|本次範圍外|

兩次本機 Linux 驗證使用 GitHub connector 取回並核對 Git blob SHA 的檔案。一次以來源目錄、一次以相同內容在本機建立的單根目錄 ZIP 測試。未下載或測試 GitHub 自動產生的完整 ZIP。兩個 JSON 的 payload 經 Python json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=True) 後計算 SHA-256，排除環境與時間。兩者均為：

`94f41b075920ab94878448c6c642cc702f48f12072e56c50d375b3ab0880bd9d`

check.py 重算此值並核對狀態，遇到重複 JSON 鍵、空白環境欄位或錯誤時區會拒絕報告。使用 --pair 時必須剛好提交 Windows 和 Linux 各一份報告。如有 commit，兩者必須相同。CI 另外檢查同一 job 的重播與額外測試報告是否對應同一 commit、平台、Python 及 JVM，並核對全部 27 組計時資料。報告內 payload.observations 的 java.groups、python.groups 是原始 capture，java.parsed、python.parsed 是語義結果。各行的 outcome 和 reason 是預期，errors 是差異。可按 arm、case、subset、id 追查。兩個 CI job 均核對執行環境及上述 payload 雜湊。詳見[跨平台驗證紀錄](../../docs/VALIDATION.md)。

僅限合成資料。沒有證據顯示 DSM Editor 的 regex 設定、擷取群組映射、事件處理或部署結果。不得用這些結果作 DSM 相容性或 production 審批。
