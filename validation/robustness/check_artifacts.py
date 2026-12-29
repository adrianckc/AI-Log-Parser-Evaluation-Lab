"""Validate the two fresh files produced by one CI job before upload."""
import math
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import ORACLE, REFERENCE
from corpus import FIELDS, SEEDS, SIZES
from run import require, stable
from check import read_report, verify


def check(replay, report, commit, system):
    env = verify(replay)
    require(commit and commit == replay["commit"] == report["commit"], "commit mismatch")
    require(system == env["os"] == report["platform"] and env["python"] == report["python"]
            and env["jvm"] == report["jvm"], "runner mismatch")
    require(report["status"] == "PASS" and report["dsm"] == "NOT_TESTED", "scope or status mismatch")
    expected = dict(seeds=SEEDS, oracle_sha256=ORACLE, observations_sha256=REFERENCE,
                    generated=dict(accept=6144, reject_lexical=3072, reject_semantic=3072),
                    comparisons=12309, long_rows=21, errors=0, examples=[],
                    python_length_guard={"1023":"accept","1024":"accept","1025":"reject"})
    require(stable(report["results"]) == stable(expected), "unexpected property results")
    lengths = {f"{kind}-length-{size}": size for kind in FIELDS for size in SIZES}
    for kind in FIELDS:
        lengths[kind+"-valid"] = None
        lengths[kind+"-trailing"] = None
    measurements = report["timings"]
    require(measurements.keys() == lengths.keys(), "incomplete timing matrix")
    for name, size in lengths.items():
        row = measurements[name]
        require(type(row["chars"]) is int and row["chars"] > 0 and
                (size is None or size == row["chars"]), "wrong input length " + name)
        for engine in ("java", "python"):
            median, p95 = row[engine]
            require(all(type(v) in (int, float) and math.isfinite(v) for v in (median, p95))
                    and 0 < median <= p95, "invalid timing " + name)


if __name__ == "__main__":
    root = Path(os.environ["RUNNER_TEMP"]) / "jvm-validation"
    check(read_report(root/"result-replay.json"), read_report(root/"robustness.json"),
          os.environ["GITHUB_SHA"], os.environ["RUNNER_OS"])
    print("Both reports match this commit and runner. All 27 timing cases are present.")
