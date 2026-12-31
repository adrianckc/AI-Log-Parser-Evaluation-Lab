"""Run the kit with an empty report directory outside the checkout, with one fresh report per runner."""
from hashlib import sha256
import os
from pathlib import Path
import platform
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import REFERENCE, read_report, verify


def main():
    source = Path(__file__).resolve().parent
    repo = source.parents[1]
    system = platform.system()
    if system not in ("Windows", "Linux") or system != os.environ["RUNNER_OS"]:
        raise SystemExit("Unexpected runner OS")
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("CI requires Python 3.12")
    for line in (source / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, filename = line.split("  ", 1)
        if sha256((source / filename).read_bytes()).hexdigest() != digest:
            raise SystemExit("Checksum mismatch: " + filename)
    work = Path(os.environ["RUNNER_TEMP"]).resolve() / "jvm-validation"
    work.mkdir()
    report = work / "result-replay.json"
    command = (["pwsh", "-NoProfile", "-NonInteractive", "-File", "run.ps1",
                "-Repo", str(repo), "-OutFile", str(report)]
               if system == "Windows" else ["bash", "run.sh", str(repo), str(report)])
    subprocess.run(["java", "-version"], check=True)
    subprocess.run(command, cwd=source, check=True, timeout=300,
                   env={**os.environ, "PYTHON": sys.executable})
    data = read_report(report)
    info = verify(data)
    if data["payload_sha256"] != REFERENCE:
        raise SystemExit("Archived report cannot satisfy current CI")
    if data["commit"] != os.environ["GITHUB_SHA"]:
        raise SystemExit("Unexpected replay commit")
    if (info["os"] != system or info["python"] != platform.python_version()
            or info["jvm"]["version"].split(".")[0] != "21"):
        raise SystemExit("Unexpected execution environment")
    body = data["payload"]
    held = body["summary"]["baseline"]["held_out"]
    metrics = held["java"]
    summary = f"""## {system} · {data['status']}

Commit `{os.environ['GITHUB_SHA']}` · Python {info['python']} · JVM {info['jvm']['version']}

| Synthetic checks | Result |
| --- | --- |
| Upstream tests | {body['upstream_tests']} |
| Replayed responses | {body['replay']['verified_rows']} |
| All comparisons, including repeats | {len(body['observations'])} |
| Baseline lexical matches | {metrics['lexical_matches']}/{held['rows']} |
| Negative rows matching the regex | {metrics['lexical_negative_matches']}/{held['negative']} |
| False positives after additional semantic validation | {metrics['semantic_false_positives']}/{held['negative']} |

Verified canonical payload SHA-256 `{data['payload_sha256']}`.

Both operating systems must match the same reference. DSM Editor was not tested.
"""
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as f:
        f.write(summary)


if __name__ == "__main__":
    main()
