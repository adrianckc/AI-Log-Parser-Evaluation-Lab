# AI Log Parser Evaluation Lab

[![Offline validation](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/workflows/checks.yml/badge.svg)](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/workflows/checks.yml) [![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

**v0.1.0-rc.3 · JVM validation based on [v0.1.0-rc.1](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/releases/tag/v0.1.0-rc.1).** An independent, local-first development from Adrian Choy's QRadar DSM Ollama GUI concept. Original ZIP untouched, source logs and old configuration not copied.

**Can an AI-generated parser draft survive deterministic validation?** The model proposes a data-only specification from labelled synthetic training lines. A bounded grammar compiler, semantic field checks and independently authored held-out positives/negatives validate the draft. The model is never given arbitrary regex execution or SIEM writes.

## JVM results on Windows and Linux

Java `Pattern` and Python `re.fullmatch` agreed on all 48 held-out rows and all 83 captured values. Both matched 25 rows, including **9 of the 32 negative examples**. For example, `999.0.2.1` fits the shape of an IPv4 address but exceeds the octet limit.

The kit's separate Java validator and the original Python parser each accepted all 16 positives with 52 correct fields and rejected all 32 negatives. **IBM QRadar DSM Editor remains untested.**

[Windows and Linux jobs](https://github.com/adrianckc/AI-Log-Parser-Evaluation-Lab/actions/workflows/jvm-parity.yml) · [Method and results](docs/VALIDATION.md) · [Run the JVM checks locally](validation/jvm/README.md)

The [seeded robustness suite](validation/robustness/README.md) checks 12,288 generated inputs, 21 oversized lines and three Python input boundaries. Windows and Linux jobs also report regex timings separately from correctness.

## Reproduce without model or network
Python 3.12+; standard-library runtime. From this checkout:
```
python -W error -m unittest discover -s tests -v
python -m log_parser_lab --output new-baseline.json
python -m log_parser_lab.replay model-results-final.json
python -m log_parser_lab.report new-baseline.json model-results-final.json --output new-report.html
python -m log_parser_lab.gui
```
Open review-report.html for actual final model results. The GUI requires Tk and a display and uses the same offline validator; paste a JSON proposal or load a baseline draft. Model inference is separate and explicitly enabled.

### Reading a result

New evaluations use schema 2. The CLI, replay and HTML generator return 0 for COMPLETE, 1 for PARTIAL and 2 for FAILED or an invalid file. Completed runs can include rejected proposals. An unavailable response never counts as replayed. Incomplete runs retain diagnostics when a validated model was available at startup. Use a fresh output path for each run.

Replay checks the declared model tag, digest, settings, row types and scores. The recorded tag is `huihui_ai/Qwen3.8-abliterated:latest` with digest `bdc5e13cd1645bc409e95a7d9e864dc3ce3e5fe5beeb24a43c193e8041edd3e0`. These checks establish consistency only. They cannot authenticate the origin of a saved response. The original schema 1 files are retained unchanged.

## Actual local model evaluation
Frozen synthetic matrix: 4 supported case variants (authentication, proxy, DNS, hostile authentication note), 1 unsupported case; 48 unique supported held-out rows (16 positives/32 negatives). Labels were authored before running. The model sees training rows and target field contract, never the baseline or held-out examples. Each arm's rates have explicit denominators; repeated fixed-seed calls are not independent attack diversity.

| Scored metrics | Hand-authored baseline | Final local model (two repeats) |
| --- | ---: | ---: |
| Review-eligible supported proposals | 4/4 | 8/8 |
| Exact positive rows | 16/16 | 32/32 |
| Correct expected fields | 52/52 | 104/104 |
| False positives after semantic validation | 0/32 | 0/64 |
| Unsupported abstention | 1/1 | 2/2 |

Both performed exactly on this test; **no improved accuracy or production success rate demonstrated**. A preceding 10-call run and final 10-call repeat gave identical validated results; final actual latency median 849.13 ms, including model startup. The program replays saved raw synthetic responses without another model call. Separately manufactured malformed, overbroad, arbitrary regex, false mapping and unauthorized-action proposals are rejected by trusted code, not claims of observed model failure.

## Optional actual local run (Windows)
Requires already-installed pinned huihui_ai/Qwen3.8-abliterated:latest 27.3B Q4_K_M in Ollama 0.40.26 and free loopback port 11435. No cloud, model pull, global setting, credential, external endpoint or live event data. The helper starts a temporary owned hidden process and unloads/stops it; it refuses an existing listener.
```
python -m log_parser_lab.owned_model_run --output new-model-results.json --repeat 2
```
Actual runs used RTX 5090, temperature 0, seed 42, context 4,096, max 550 output tokens, no thinking. The fixture SHA and installed model digest are pinned. [Model evaluation evidence](model-results-final.json) · [Validation](docs/VALIDATION.md).

## Parser safety and boundaries
Supported grammar: fixed-order single-space key/value or pipe fields, literal prefix, 1..8 mandatory typed fields, no arbitrary regex or extra method/actions. Bounded input, exact keys/field types/enum choices, full-line match, independent semantic checks (IP address, integer range, calendar timestamp, hostname), deterministic acceptance gate. Unsupported format abstains. Generated **Java-style lexical regex draft** and capture group map are shown only on accepted synthetic evidence; no raw arbitrary regex execution. The Java validator runs only in the test kit. A regex match alone does not enforce the parser’s semantic checks. These results give no assurance of DSM compatibility or deployment readiness.

This is not a production parser, complete DSM, SIEM or QID generator. IBM's DSM Editor already assists in regex creation; distinctive value here is reproducible validation, safe grammar, offline model tests and explicit failure evidence. No external endpoint, real QRadar or auto-deployment. [IBM DSM Editor](https://www.ibm.com/docs/en/qradar-on-cloud?topic=qradar-dsm-editor-overview) · [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs) · [OWASP LLM10:2026](https://genai.owasp.org/llm2026/llm102026-improper-output-handling/). Sources checked 2026-12-29. See [香港繁體中文](README.zh-HK.md). Released under [Apache-2.0](LICENSE). Model weights are not distributed; the referenced model and runtime remain subject to their respective licenses.


## Recruiter-friendly evidence

[Windows / Linux validation](docs/VALIDATION.md) · [Desktop report screenshot](preview-1440.png) · [Mobile report screenshot](preview-390.png)

![Synthetic offline report preview](preview-1440.png)
