"""Re-evaluate saved synthetic proposals offline. Identity checks do not attest origin."""
import argparse
import json
import math
from pathlib import Path
import sys

from .__main__ import aggregate, completion, exit_code, fixture, unavailable
from .core import ProposalError, evaluate, exact, require, strict_json
from .model import DIGEST, MODEL, OPTIONS, PORT


def same(left, right):
    # Python equality treats booleans as integers. Compare canonical JSON types too.
    def encode(value):
        return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return encode(left) == encode(right)


def validate_identity(identity):
    exact(identity, ("tag", "digest", "details", "ollama_version", "options", "think", "transport"), "model")
    require(identity["tag"] == MODEL and identity["digest"] == DIGEST, "unexpected model identity")
    require(same(identity["options"], OPTIONS) and identity["think"] is False
            and identity["transport"] == f"HTTP 127.0.0.1:{PORT} only", "unexpected inference settings")
    require(type(identity["details"]) is dict and type(identity["ollama_version"]) is str
            and identity["ollama_version"].strip(), "invalid runtime metadata")


def validate_measurement(value):
    exact(value, ("latency_ms", "prompt_eval_count", "eval_count", "done_reason"), "measurement")
    ms = value["latency_ms"]
    require(type(ms) in (int, float) and ms >= 0 and (type(ms) is int or math.isfinite(ms)),
            "invalid latency")
    for key in ("prompt_eval_count", "eval_count"):
        n = value[key]
        require(n is None or (type(n) is int and n >= 0), "invalid token count")
    require(value["done_reason"] is None or type(value["done_reason"]) is str, "invalid done reason")


def verify_record(record, *, mode="model"):
    cases, digest = fixture()
    index = {c["id"]: c for c in cases}
    require(type(record) is dict and mode in ("baseline", "model"), "invalid evidence")
    schema = record.get("schema_version")
    require(type(schema) is int and schema in (1, 2), "unsupported evidence schema")
    keys = ["schema_version", "mode", "model", "fixture_sha256", "repeats", "cases", "summary", "limitations"]
    exact(record, keys + (["status"] if schema == 2 else []), "record")
    require(record["mode"] == mode and record["fixture_sha256"] == digest, "evidence/fixture mismatch")
    require(type(record["limitations"]) is list and all(type(v) is str for v in record["limitations"]),
            "invalid limitations")
    if mode == "model":
        validate_identity(record["model"])
    else:
        require(record["model"] is None, "unexpected baseline model")
    repeats, rows = record["repeats"], record["cases"]
    require(type(repeats) is int and 1 <= repeats <= 3 and type(rows) is list
            and len(rows) == len(cases) * repeats, "missing or excessive evidence")
    seen, replayed = set(), []
    missing = 0
    for row in rows:
        exact(row, ("case_id", "repeat", "expected_decision", "measurement", "raw_model_output", "result"), "row")
        name, repeat = row["case_id"], row["repeat"]
        require(type(name) is str and name in index and type(repeat) is int and 1 <= repeat <= repeats,
                "invalid evidence row identity")
        require((name, repeat) not in seen, "duplicate evidence row")
        seen.add((name, repeat))
        case, raw, measurement = index[name], row["raw_model_output"], row["measurement"]
        if mode == "baseline":
            require(raw is None and measurement is None, "invalid baseline row")
            result = evaluate(case["baseline"], case)
        elif raw is None:
            require(measurement is None, "measurement without response")
            result = unavailable()
            missing += 1
        else:
            require(type(raw) is str and len(raw.encode("utf-8")) <= 8192, "invalid response")
            validate_measurement(measurement)
            try:
                obj = strict_json(raw)
            except ProposalError:
                obj = None
            result = evaluate(obj, case)
        require(same(row["result"], result) and row["expected_decision"] == case["expected_decision"],
                "stored finding differs from offline replay")
        replayed.append({"expected_decision": case["expected_decision"], "result": result})
    summary = aggregate(replayed)
    require(same(record["summary"], summary), "stored aggregate differs from replay")
    status = completion(replayed)
    require(schema == 1 or record["status"] == status, "incorrect completion status")
    return {"verified_rows": len(rows) - missing, "unavailable_rows": missing, "status": status,
            "fixture_sha256": digest, "summary": summary, "network_used": False}


def read_record(path):
    with path.open("rb") as stream:
        return strict_json(stream.read(1048577), 1048576)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    args = parser.parse_args(argv)
    try:
        result = verify_record(read_record(args.result))
        print(json.dumps(result, sort_keys=True, indent=2))
        return exit_code(result["status"])
    except (ValueError, OSError, RecursionError) as exc:
        print("Replay failed:", str(exc) if isinstance(exc, ProposalError) else "invalid file", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
