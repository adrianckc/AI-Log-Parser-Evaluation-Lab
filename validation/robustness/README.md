# Seeded parser checks and regex timings

Run from the branch root with Python 3.12 and JDK 21. Pick an unused output path outside the checkout.

```sh
python -I -B -W error validation/robustness/verify.py --out ../robustness.json
```

The [Windows and Linux workflow](../../.github/workflows/jvm-parity.yml) runs this after the [frozen replay](../jvm/README.md). Each runner's 14-day artifact includes a separate `robustness.json` file. Before upload, [check_artifacts.py](check_artifacts.py) requires the replay and robustness reports to agree on the current commit, OS, Python and JVM, checks all result totals and both reference digests, and requires all 27 timing cases. Inspect the job conclusion before using an artifact. Failed runs may retain partial files. The original 48 held-out inputs and the new generated cases have separate denominators.

## What must pass

[corpus.py](corpus.py) constructs inputs, raw capture groups, typed values and rejection stages without importing the parser or JVM. The suite checks the frozen input and expectation digest before loading the pinned parser. It verifies that all 12 baseline and saved model drafts share the three expected expressions and group maps, counting AUTH and HOSTILE together. It then tests each distinct expression once per input. No new inference takes place.

Four fixed seeds (42, 1984, 65537, 20261230) each generate 256 families for each of AUTH, PROXY and DNS. Every family includes four related inputs.

| Property | Rows | Expected behavior |
| --- | ---: | --- |
| Valid event | 3,072 | Capture exact strings and return the expected typed fields |
| Related valid event | 3,072 | Toggle the action, complement the integer within range, or swap DNS case while preserving normalized output |
| Invalid value with valid shape | 3,072 | Match and capture, then reject invalid IPs, dates, integers or hostname labels |
| Extra suffix | 3,072 | Reject the entire input at the lexical stage, including trailing whitespace and control characters |

The 12,288 generated lines are distinct but correlated by design. They cannot estimate production error rates. Each engine is checked against the expected values and the other engine. Unexpected acceptance, rejection at the wrong stage, a changed capture or a type mismatch fails the job. On row differences, the JSON contains up to ten examples with case, seed, index and mutation in the ID. Use the ID to regenerate that row with `corpus.rows(kind)`.

Each expression also receives seven oversized tokens at total line lengths 1,023, 1,024, 1,025, 4,096, 16,384, 65,536 and 1,048,576 ASCII characters. All 21 lines must fail the lexical check. A separate Python-only grammar with five legal hostnames isolates the parser's input limit. All three boundary lines match that grammar. The parser must accept 1,023 and 1,024 characters and reject 1,025.

The 12,309 paired observations exclude the three Python-only guard checks. The second digest below covers raw and parsed observations, line hashes and test metadata. It excludes timings and host information. Both runners must reproduce it. Review changes to the generator and contracts independently before revising either digest.

- Input and expectation SHA-256 `99f4a7e6995913973b7e4543319e9d77c153767b648a393c0f4f78a93beb6b33`
- Observation SHA-256 `989589cccd684488c79a142f132dc1a368b31bf2f41f59157a69da18bcdc6cf6`

## How to read timings

Each engine attempts a full-line match on a valid line, a line with trailing punctuation and seven oversized inputs per expression. [RegexTiming.java](RegexTiming.java) measures inside the JVM and [verify.py](verify.py) uses the Python monotonic performance counter. The caller supplies only compiler-generated patterns and synthetic lines. Each worker has a 90-second subprocess timeout.

After warm-up, the report lists the median and nearest-rank p95 of 21 batch means in nanoseconds per match attempt. Each batch repeats one input 1,000 times. The measurements include loop overhead and exclude startup, pattern compilation, transport, capture extraction and semantic validation. The bounded tokens can reject an input well before its end. A 1 MiB case therefore does not measure scanning 1 MiB of text. Shared runner load, JIT warm-up and allocation affect timings. They are diagnostic and carry no latency threshold.

No real events, SIEM or QRadar DSM Editor are involved. This suite tests only the specified synthetic properties.
