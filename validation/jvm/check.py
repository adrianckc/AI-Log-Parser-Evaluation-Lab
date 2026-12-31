"""Check an unambiguous JSON report against the measured replay reference."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys

REFERENCE = "3c872380ee52e25b6391f5c61005bb8970671d95a6375a8685530e5f5d8c0e6d"
ARCHIVES = {
    "v0.1.0-rc.1": "94f41b075920ab94878448c6c642cc702f48f12072e56c50d375b3ab0880bd9d",
    "v0.1.0-rc.2": "70780461755cadb0f5f3775b3d48833133dad95666a7e288fa92b53baad636ba",
    "v0.1.0-rc.3": "3db7af3324afae2c8f31554d8953ddfae6c82b3f7d89e36dcf24a1f759bbdcf1"
}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError(f"invalid JSON number {value}")


def read_report(path):
    with path.open("rb") as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise ValueError("report larger than 1 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def verify(report):
    raw = json.dumps(report["payload"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    expected = ARCHIVES.get(report["payload"]["pins"]["tag"], REFERENCE)
    if not (hashlib.sha256(raw).hexdigest() == report["payload_sha256"] == expected
            and report["status"] == "PASS" and report["dsm"] == "NOT_TESTED"
            and report["operational_approval"] is False):
        raise ValueError("status, scope or payload differs from the measured reference")
    env = report["environment"]
    if not isinstance(env, dict) or not isinstance(env.get("jvm"), dict):
        raise ValueError("missing execution environment")
    for obj, keys in [(env, ("os", "arch", "python", "hkt")), (env["jvm"], ("version", "vm"))]:
        for key in keys:
            if not isinstance(obj.get(key), str) or not obj[key].strip():
                raise ValueError(f"invalid environment field {key}")
    if datetime.fromisoformat(env["hkt"]).utcoffset() != timedelta(hours=8):
        raise ValueError("expected Hong Kong time")
    return env


def verify_platforms(reports):
    environments = [report["environment"] for report in reports]
    systems = {env["os"] for env in environments}
    if len(environments) != 2 or systems != {"Windows", "Linux"}:
        raise ValueError("expected one Windows and one Linux report")
    if reports[0].get("payload_sha256") != reports[1].get("payload_sha256"):
        raise ValueError("reports from different replay versions")
    if reports[0].get("commit") != reports[1].get("commit"):
        raise ValueError("reports from different commits or missing one commit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", action="store_true", help="require one Windows and one Linux report")
    parser.add_argument("reports", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        reports = [read_report(path) for path in args.reports]
        environments = [verify(report) for report in reports]
        if args.pair:
            verify_platforms(reports)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        sys.exit("CHECK FAILED: " + str(exc))
    for env in environments:
        print("REFERENCE MATCH", env)


if __name__ == "__main__":
    main()
