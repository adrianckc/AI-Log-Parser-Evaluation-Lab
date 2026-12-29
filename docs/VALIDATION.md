# Validation — 2026-12-29 HKT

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
