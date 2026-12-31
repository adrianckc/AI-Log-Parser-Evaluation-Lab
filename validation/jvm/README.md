# JVM parity on GitHub Actions

Pushes to `validation/jvm-parity`, pull requests targeting `main` and pushes to `main` containing this workflow start [two native jobs](../../.github/workflows/jvm-parity.yml) on Windows and Ubuntu with Temurin 21 and Python 3.12. Check the [Actions runs](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions?query=branch%3Avalidation%2Fjvm-parity) for the exact commit. Both jobs must pass. Each verifies the same pinned replay digest and checks that the replay and robustness reports agree on commit, OS, Python and JVM. Successful runs retain both JSON files for 14 days. A failed run may contain partial diagnostics. [The first successful run](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/workflows/jvm-parity.yml) matched the original Linux reference on both platforms. This is a synthetic JVM test only. DSM Editor remains untested.

To run from the checkout root without copying the kit, run the following commands in order with Python 3.12 and JDK 21 on PATH. Use a fresh filename outside the repository.

```sh
python -I -B validation/jvm/selftest.py
python -I -B validation/jvm/run.py --repo . --out ../jvm-result.json
python -I -B validation/jvm/check.py ../jvm-result.json
```

From the checkout root, use `bash validation/jvm/run.sh .` on Linux or `.\validation\jvm\run.ps1 -Repo .` on Windows. By default the launchers write a unique result beside the checkout. For a custom path use a second argument on Linux or `-OutFile` on Windows. A detached copy of this kit continues to use its own directory by default.

To compare two downloaded replay files use `python -I -B validation/jvm/check.py --pair ../win/result-replay.json ../linux/result-replay.json`. This checks both platform labels and payloads. Commit identifiers must agree when present. Two local reports can both omit the commit. Verify the GitHub run and commit separately. Metadata alone cannot prove where a file ran.

Use the v0.1.0-rc.3 checkout or its source ZIP. This kit pins the v0.1.0-rc.3 package metadata and CLI, the unchanged parser, fixtures, tests and saved responses. The archived Linux reports remain readable as rc.1 evidence. Unexpected input changes stop validation. Review each change independently before updating any pins or expectations.

---

# Java Pattern × Python parser 離線驗收套件

**2026-12-29 HKT**　GitHub Actions 原生 Windows 同 Linux JVM 驗收均通過。QRadar DSM Editor 未測試。

Java 與 Python 在 48 條受支援 held-out 上同樣匹配 25 條，當中 9 條是標記為負例的資料。只有再做欄位語義驗證，才得到 16 條正例全對、32 條負例全拒絕的結果。直接採用 regex 會遺漏這 9 條的拒絕條件。

## 版本及來源

目前套件使用 v0.1.0-rc.3，歷史測試基於 [rc.1 原始碼](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/commit/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c)。[分支驗證紀錄](../../docs/VALIDATION.md) 另列 Windows 同 Linux 執行環境、結果及限制。

- [原驗證紀錄](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/v0.1.0-rc.1/docs/VALIDATION.md)
- [parser 原碼](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c/log_parser_lab/core.py) · [原測試](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c/tests/test_parser.py) · [CI](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c/.github/workflows/checks.yml)
- [原合成資料](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c/examples/frozen_cases.json) · [已儲存模型輸出](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/blob/a4b335be8bdc0fe2820c0c22219d88cf0b3f386c/model-results-final.json)

## 執行

以下例子假設已將 validation/jvm 複製到 repo 以外。亦可以直接在 repo 根目錄執行上方指令。使用現有對應版本目錄，或另取 [v0.1.0-rc.3 源碼 ZIP](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/archive/refs/tags/v0.1.0-rc.3.zip)，源碼 ZIP 可直接作為參數。從複製出來的套件目錄執行。程式只使用 Python 3.12+ 標準庫和 Java source-file mode，建議完整 JDK 21。java 在 PATH 上即可，不必另外執行 javac。若設定 PYTHON，值應為單一 Python 執行檔路徑，不含參數。

### Windows PowerShell

```powershell
py -3 --version
java -version
Get-Content .\SHA256SUMS | ForEach-Object {
    $hash, $name = $_ -split '  ', 2
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash -ne $hash) { throw "Mismatch $name" }
}
.\run.ps1 -Repo 'C:\src\AI-Log-Parser-Evaluation-Lab'
```

如禁止執行 PowerShell 腳本，可逐行執行下列指令。任一步失敗即停止。沒有 py launcher 時可改用已核實版本的 python。重跑請更改輸出檔名。

```powershell
py -3 -I -B selftest.py
py -3 -I -B run.py --repo 'C:\src\AI-Log-Parser-Evaluation-Lab' --out windows-01.json
py -3 -I -B check.py windows-01.json
```

### Linux / WSL

```bash
python3 --version
java -version
sha256sum -c SHA256SUMS
bash ./run.sh "$HOME/src/AI-Log-Parser-Evaluation-Lab"
```

兩個入口都會跑 13 項對照器自測、原有測試及完整對照。由 repo 內執行時，預設在 repo 的上層目錄建立 result-*.json。獨立副本則預設寫入套件目錄。成功須見 PASS 和 REFERENCE MATCH，最終 exit code 0。以前的 evidence/ 不會被覆寫。check.py 預設逐份驗證，使用 --pair 才會要求一份 Windows 同一份 Linux 報告。請另外查閱 environment，以辨認實際平台。若缺源碼，仍可用 python3 -I -B selftest.py 及 python3 -I -B check.py evidence/linux-py312.json 驗證套件與已存證據，這兩步不會啟動 JVM。

## 檔案及信任範圍

- ACCEPTANCE.md 列出逐層門檻、負例及實測範圍。Codex-Prompt.txt 可直接交給本機 Codex。
- expected.json 是分開編寫的預期表。原資料以 case、subset、id 定位。新增資料的 line 也在表內。pins.json 固定這份表、Java 程式和 12 個所需上游檔案。runner 核對必要檔案的實際位元組，不驗證完整 Git 歷史。來源與模型檔保留在原 repo。
- run.py 將已核對的檔案複製到臨時目錄，在該處執行原測試、重播及 Java。無網絡、模型推理或 SIEM 呼叫。若 git 設定或編輯器改變換行，請改用固定源碼 ZIP，切勿放寬雜湊檢查。
- PatternProbe.java 是 runner 內部 worker，只供固定的合成測試使用。不要自行輸入外部 regex。Base64 傳輸保留 NUL、換行及非 ASCII 字元。僅傳遞由原有受限編譯器重建並已核對的 draft、案例代號、行號和輸入，不傳遞 oracle 或 Python 結果。
- evidence/ 收錄兩次 Linux 實測的原始 JSON。SHA256SUMS 與報告雜湊只用作檢查內容一致性，不提供身份認證或平台證明。上游 synthetic 資料及衍生測試值的來源聲明見 NOTICE 和 LICENSE。
