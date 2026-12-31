# Validation

## v0.1.0

[PR #2](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/pull/2) added strict replay checks, completion status and regression tests. The rc.3 merge commit `2eb3e28` passed [four Python jobs](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52941058795) and [two JVM jobs](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52941058787) on main. The [v0.1.0 release](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/releases/tag/v0.1.0) links the final revision's CI and downloadable evidence.

Run the [Python checks](../.github/workflows/checks.yml) and [JVM checks](../.github/workflows/jvm-parity.yml) on the exact revision. Both platforms must pass 45 unit tests (33 original and 12 regression tests), 13 harness tests, 258 frozen comparisons, 12,309 robustness checks, the extracted source ZIP and Tk smoke tests. Chrome checks the report at three viewport sizes on Ubuntu. The model failure cases use offline mocks. They make no new inference calls.

The canonical replay payload retains the archived observations. Only source pins, test count, status and unavailable count changed from rc.2. Current SHA-256 is `3c872380ee52e25b6391f5c61005bb8970671d95a6375a8685530e5f5d8c0e6d`. See [acceptance criteria](../validation/jvm/ACCEPTANCE.md) for denominators and scope. Timing measurements are diagnostic. DSM Editor and production SIEM integration remain untested.

## v0.1.0-rc.2

[PR #1](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/pull/1) merged at `8a0d995`. All six main-branch jobs passed in the [JVM](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52929307141) and [Python](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52929307160) workflows. See the release notes for the final candidate runs.

The package version and CLI description changed after the merge. The new canonical replay reference was derived by replacing only the pins in the archived payload. The archived observations, fixtures, parser rules and independent expectations remain unchanged. The two historical Linux reports retain their original digest. CI at that revision required the rc.2 digest below.

`70780461755cadb0f5f3775b3d48833133dad95666a7e288fa92b53baad636ba`

## Windows and Linux JVM results

On 2026-12-29 HKT, [GitHub Actions run 52556681468](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468) tested [commit 161f16b](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/commit/161f16b5cc3b99c1ada0c152abbb05cf1e595805) on the JVM validation branch. The [workflow](../.github/workflows/jvm-parity.yml) covers pushes to `validation/jvm-parity` and pull requests targeting `main`. Pushes to `main` also run both jobs. The tagged rc.1 snapshot predates these checks.

| Runner | Python | Temurin JVM | Result |
| --- | --- | --- | --- |
| [Native Windows](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468/job/162612867768) | 3.12.10 | 21.0.13.1+2-LTS | PASS |
| [Ubuntu](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681468/job/162612868339) | 3.12.16 | 21.0.13.1+2-LTS | PASS |

### What matched

The harness regenerated the restricted drafts from the baseline and two saved model passes. It verified all 10 saved responses without contacting a model. Each pass produced four supported drafts and one correct abstention. AUTH and HOSTILE share a pattern, so the 12 compiled drafts contain three distinct expressions.

Each runner checked 3 × (48 held-out + 8 training + 30 additional boundary cases) = 258 comparisons. The three passes reuse the same inputs. The unsupported case was scored separately. Each pass gave the same held-out results against the [independent expectations](../validation/jvm/expected.json).

| Held-out check per pass | Java | Python |
| --- | ---: | ---: |
| Full-line matches | 25/48 | 25/48 |
| Correct raw captures across those matches | 83/83 | 83/83 |
| Negative examples matching the expression | 9/32 | 9/32 |
| Exact positives after semantic validation | 16/16 | 16/16 |
| Correct typed fields on positives | 52/52 | 52/52 |
| False positives after semantic validation | 0/32 | 0/32 |

### Why the nine negative matches matter

`Matcher.matches()` and Python `fullmatch()` both allowed two invalid IPv4 addresses, two invalid timestamps, two invalid integers and three invalid hostnames. The [Java test helper](../validation/jvm/PatternProbe.java) applies extra checks after matching. The original [Python parser](../log_parser_lab/core.py) applies its own checks. Both rejected those nine rows. The other 23 negatives failed the lexical match itself. These counts apply only to this synthetic set.

Both jobs verified the same canonical payload SHA-256, excluding environment metadata and time.

`94f41b075920ab94878448c6c642cc702f48f12072e56c50d375b3ab0880bd9d`

The workflow retains each runner's JSON artifact for 14 days. For reproduction, follow the [local instructions](../validation/jvm/README.md) and [acceptance criteria](../validation/jvm/ACCEPTANCE.md). The [original Python workflow](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52556681234) also passed all four OS and Python combinations.

**Scope.** No real SIEM or QRadar DSM Editor was used. The Java validation helper is separate from the regex and has no deployment role. The original reports and the Python-only CLI describe their own test scope. The later JVM evidence is recorded here.

## Additional robustness checks

The [seeded property suite](../validation/robustness/README.md) adds a separate gate for each runner. It compares 12,309 inputs against typed expectations, checks the Python line-length guard separately and records 27 timing cases per engine. See the [branch runs](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions?query=branch%3Avalidation%2Fjvm-parity) for results on commits containing this suite. The original run linked above predates these additions.

### Review and reproduction

The first [Windows and Ubuntu property run](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/runs/52634389648) on `fa3b5d6` produced 12,309 comparisons and zero differences per runner. All 21 oversized inputs failed the lexical check. A separate Python grammar accepted 1,023 and 1,024 characters and rejected 1,025. Both operating systems returned the same observation digest. The two jobs reused the same synthetic corpus.

For a new commit, verify both native jobs and their commit identifiers. A replay report covers only the frozen matrix. The companion robustness report covers generated cases and timing diagnostics. A successful reference check on two copies of one OS report does not demonstrate cross-platform parity.

The lab pins twelve upstream inputs for reproducibility. A change to any pinned file stops replay before comparison. Review the change, update independent expectations where justified and retain the prior evidence before deliberately revising reference digests. This workflow evaluates the frozen contract only.

## Original local validation — 2026-12-29 HKT

Local validation snapshot for v0.1.0-rc.1, performed before GitHub publication. The Actions tab records subsequent GitHub CI.

- Original source archive hash checked before and after, identical; no original data/config/logs or binaries copied.
- Frozen independent training/held-out fixture: 4 supported variants × (4 positive + 8 negative) held-out, 1 unsupported. Python parser contract; fixed seeds and labels before inference. Model calls never contain held-out data or baseline. Unsupported cases scored separately.
- Actual model on Windows RTX5090 Qwen3.8 27.3B Q4_K_M, Ollama 0.40.26. Initial 10 calls and final 10 calls after response-validation hardening; identical validated results. Final 8/8 review-eligible supported drafts, 2/2 abstentions; 32/32 exact positives, 104/104 fields, 0/64 false-positive matches, 849.13 ms median request. First and final had identical validated outputs; final repeated raw JSON was identical by case. Hand-authored baseline 16/16 positives, 52/52 fields and 0/32 false matches in one pass; no model superiority established. 48 unique supported held-out rows, repeated not independent new samples.
- Actual Windows Python 3.14.0 and Linux WSL Python 3.12.3 each passed 33 unittest methods, including crafted wrong fields/order, extra action, arbitrary regex, malformed JSON, bounds, dates/IPs, unsupported formats, signature-free evidence tampering replay rejection. Independently replayed all ten final model proposals offline; identical baseline JSON and rendered HTML SHA-256 across OS. Actual Linux model inference not run.
- Actual Windows Tk GUI: baseline, stored local model draft, invalid input reject and unsupported abstention verified. Windows headless Edge offline report at 1440x900, 768x1024 and 390x844 validated expected ten rows and headline metrics, zero remote requests, JS/page errors and page-width overflow.
- Both temporary owned model processes exited; port 11435 no longer reachable; local log confirmed disabled cloud, loopback and full GPU offload, GPU returned to idle. Raw diagnostic logs excluded to avoid unrelated system/environment metadata.
- Java compiler/JVM not installed on checked environments. Java-style lexical draft not executed, actual IBM QRadar DSM/DSM Editor not tested; do not claim compatibility or deployment. Semantic bounds in Python are not encoded completely in regex. CI workflow supplied; GitHub Actions not run because candidate private. No third-party runtime dependencies; preview uses existing Playwright/Edge, no installed dependencies changed. No real-user/advisory/company records or SIEM calls.
- Model raw output is inert synthetic evidence, not instructions. Gate only accepts safe bounded draft and no operational approval. This synthetic small experiment is not production assurance.


- Gitleaks 8.30.1 default-rule candidate scan: zero findings; not a guarantee of absence of all sensitive data.

## Public-candidate review

The published source is the independent lab; the original personal archive and its original settings, logs and data are not distributed. Source archive identifiers were omitted from the public validation metadata. Historical local test evidence is retained as measured; GitHub Actions records the current CI outcome.
