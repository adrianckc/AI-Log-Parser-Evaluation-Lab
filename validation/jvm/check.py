"""Compare the full canonical payload with the measured Linux reference."""
from pathlib import Path
import hashlib
import sys
import json

REFERENCE = "94f41b075920ab94878448c6c642cc702f48f12072e56c50d375b3ab0880bd9d"


def verify(report):
    raw = json.dumps(report["payload"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if not (hashlib.sha256(raw).hexdigest() == report["payload_sha256"] == REFERENCE
            and report["status"] == "PASS" and report["dsm"] == "NOT_TESTED"
            and report["operational_approval"] is False):
        raise ValueError("status, scope or payload differs from the measured reference")
    return report["environment"]


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit("Usage: python check.py report.json [report2.json ...]")
    for arg in sys.argv[1:]:
        try:
            env = verify(json.loads(Path(arg).read_bytes()))
            print("REFERENCE MATCH", env)
        except (OSError,ValueError,KeyError,TypeError) as e:
            sys.exit("CHECK FAILED: "+str(e))
