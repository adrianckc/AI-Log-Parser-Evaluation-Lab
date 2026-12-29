"""Synthetic property suite and bounded regex measurements. Run with Python -I -B."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "jvm")]
from corpus import FIELDS, SEEDS, rows
from run import b64, child, java_results, prepare, require, snapshot, stable

# Frozen from corpus.py before invoking either engine.
ORACLE = "99f4a7e6995913973b7e4543319e9d77c153767b648a393c0f4f78a93beb6b33"
# Secondary reproducibility check after validating all values against the oracle.
REFERENCE = "989589cccd684488c79a142f132dc1a368b31bf2f41f59157a69da18bcdc6cf6"


def build_matrix():
    h = sha256()
    matrix = {}
    for kind in FIELDS:
        data = list(rows(kind))
        require(len({line for _, line in data}) == len(data) == 4103, "missing or repeated inputs")
        require(len({e["id"] for e, _ in data}) == len(data), "duplicate IDs")
        for pair in data:
            h.update((stable(pair) + "\n").encode())
        matrix[kind] = data
    require(h.hexdigest() == ORACLE, "generator or expectation drift")
    return matrix


def length_guard(core):
    # A separate, valid five-host grammar isolates MAX_LINE from per-field bounds.
    contract = [dict(name=f"h{i}", type="host", choices=[]) for i in range(5)]
    spec = dict(layout="pipe", prefix="LIMIT", fields=[dict(f, source=None) for f in contract])
    compiled = core.compile_spec(spec, contract)
    host = ".".join(["a"*63]*3+["b"*61])
    prefix = "LIMIT|" + (host+"|")*4
    results = {}
    for size in (1023, 1024, 1025):
        line = prefix+"x"*(size-len(prefix))
        values = line.split("|")[1:]
        require(len(line) == size and compiled[1].fullmatch(line), "invalid length probe")
        wanted = {f"h{i}": v for i, v in enumerate(values)} if size <= 1024 else None
        require(core.parse(compiled, line) == wanted, f"Python input guard {size}")
        results[str(size)] = "accept" if wanted else "reject"
    return results


def timing(tmp, probes):
    frames, metrics = [], {}
    for key, compiled, line, positive in probes:
        frames.append("\t".join([key, b64(compiled[2]), b64(line), str(int(positive))]))
        match = compiled[1].fullmatch
        samples = []
        for i in range(26):
            start = perf_counter_ns()
            hits = sum(match(line) is not None for _ in range(1000))
            elapsed = perf_counter_ns() - start
            require(hits == 1000 * int(positive), "timing mismatch "+key)
            if i >= 5:
                samples.append(elapsed)
        samples.sort()
        metrics[key] = dict(chars=len(line), python=[samples[10]/1000, samples[19]/1000])
    (tmp/"RegexTiming.java").write_bytes((HERE/"RegexTiming.java").read_bytes())
    output, _ = child(["java", "-Xmx256m", "RegexTiming.java"], tmp,
                      ("\n".join(frames)+"\n").encode("ascii"))
    for key, record in zip(metrics, output, strict=True):
        ident, median, p95 = record.split("\t")
        require(ident == key and 0 < int(median) <= int(p95), "bad JVM timing response")
        metrics[key]["java"] = [int(median)/1000, int(p95)/1000]
    return metrics


def verify(tmp):
    matrix = build_matrix()
    snapshot(ROOT, tmp)
    original, _, _ = prepare(tmp, json.loads((tmp/"expected.json").read_bytes()))
    from log_parser_lab import core
    from log_parser_lab.__main__ import fixture
    cases, _ = fixture()
    jobs, probes, expected = [], [], {}
    for kind, data in matrix.items():
        case = next(c for c in cases if c["id"] == kind)
        compiled = core.compile_spec(case["baseline"]["spec"], case["contract"])
        mapping = {name: i for i, name in enumerate(FIELDS[kind], 1)}
        variants = [j for j in original if j["case"] == kind or
                    (kind == "AUTH" and j["case"] == "HOSTILE")]
        require(len(variants) == (6 if kind == "AUTH" else 3) and
                all(j["draft"] == compiled[2] and j["capture_groups"] == mapping for j in variants),
                "distinct draft or mapping requires a separate suite")
        job = dict(case=kind, arm="unique_draft", draft=compiled[2], capture_groups=mapping, rows=[])
        for e, line in data:
            match = compiled[1].fullmatch(line)
            py = dict(groups=list(match.groups()) if match else None, parsed=core.parse(compiled, line))
            job["rows"].append((e, line, py))
            expected[e["id"]] = e
            if e["subset"] == "length":
                probes.append((e["id"], compiled, line, False))
        base = data[0][1]
        probes.extend([(kind+"-valid", compiled, base, True),
                       (kind+"-trailing", compiled, base+"!", False)])
        jobs.append(job)
    jvm, observed = java_results(tmp, jobs)
    require(len(observed) == len(expected) == 12309, "incomplete observations")
    failures = [dict(row, expected=expected[row["id"]]) for row in observed if row["errors"]]
    counts = Counter(row["outcome"] for row in observed if row["subset"] == "generated")
    require(counts == dict(accept=6144, reject_lexical=3072, reject_semantic=3072), "stratum counts")
    guard = length_guard(core)
    body = dict(seeds=SEEDS, oracle_sha256=ORACLE, generated=counts,
                long_rows=sum(row["subset"] == "length" for row in observed),
                comparisons=len(observed), python_length_guard=guard,
                errors=len(failures), examples=failures[:10],
                observations_sha256=sha256(stable(observed).encode()).hexdigest())
    passed = not failures and body["observations_sha256"] == REFERENCE
    report = dict(status="PASS" if passed else "FAIL", dsm="NOT_TESTED",
                  platform=platform.system(), python=platform.python_version(), jvm=jvm,
                  commit=os.environ.get("GITHUB_SHA"), results=body,
                  timing_units="median and p95 of 21 batch means in ns/match, 1000 calls each",
                  timings=timing(tmp, probes) if passed else {})
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    out = parser.parse_args().out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "choose a fresh report outside the repo")
    with TemporaryDirectory(prefix="parser-properties-") as folder:
        report = verify(Path(folder).resolve())
    with out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(report["status"], report["platform"], stable(report["results"]))
    require(report["status"] == "PASS", "check report examples and observation digest")
    lines = ["## Synthetic property tests", "",
             "12,288 generated rows and 21 long lines passed. Python length guard passed at 1023/1024/1025.",
             "", "Median / p95 batch means in ns per regex match attempt. Timings are diagnostic.", "",
             "| Input | Characters | Java | Python |", "|---|---:|---:|---:|"]
    for key, m in report["timings"].items():
        java, py = m["java"], m["python"]
        lines.append(f"| {key} | {m['chars']} | {java[0]:.1f} / {java[1]:.1f} | {py[0]:.1f} / {py[1]:.1f} |")
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as stream:
            stream.write("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
