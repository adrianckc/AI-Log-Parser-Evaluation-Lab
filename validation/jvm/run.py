"""Offline JVM/Python differential test. Use python -I -B run.py --repo PATH."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from zipfile import ZipFile, BadZipFile
from contextlib import nullcontext
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta

KIT = Path(__file__).resolve().parent
PIN_HASH = "85a28470646193e700e2e53fe77e5ab8f8beafe7637e06cce22adbd0afe83ea5"
HKT = timezone(timedelta(hours=8))
ARMS = ("baseline", "model1", "model2")


class Failure(Exception):
    pass


def require(ok, msg):
    if not ok:
        raise Failure(msg)


def stable(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    with path.open("rb") as f:
        data = f.read(1048577)
    require(len(data) <= 1048576 and digest(data) == expected, "SHA-256 mismatch: "+str(path))
    return data


def b64(s):
    return base64.b64encode(s.encode("utf8")).decode("ascii")


def un64(s):
    return base64.b64decode(s, validate=True).decode("utf8")


def typed(s):
    if s.startswith("I"):
        return int(s[1:])
    require(s.startswith("S"), "missing type")
    return un64(s[1:])


def child(cmd, tmp, data=b""):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")
           and k.upper() not in {"CLASSPATH","JAVA_TOOL_OPTIONS","_JAVA_OPTIONS","JDK_JAVA_OPTIONS"}}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    proc = subprocess.run(cmd, input=data, capture_output=True, timeout=90, cwd=tmp, env=env)
    err = proc.stderr.decode("utf8", "replace")
    if proc.returncode:
        raise Failure(f"{cmd[0]} exited {proc.returncode}: "+err[-2000:])
    return proc.stdout.decode("ascii").splitlines(), err


def snapshot(repo, tmp):
    pins = json.loads(checked(KIT/"pins.json", PIN_HASH))
    require(not tmp.is_relative_to(repo), "use a temporary folder outside the repository")
    for name, sha in pins["kit"].items():
        (tmp/name).write_bytes(checked(KIT/name, sha))
    with (nullcontext(None) if repo.is_dir() else ZipFile(repo)) as archive:
        for name, sha in pins["source"].items():
            if archive is None:
                data = checked(repo/name, sha)
            else:
                # Never extract archive paths, write only names from the pinned manifest.
                candidates = [i for i in archive.infolist()
                              if i.filename == name or i.filename.partition("/")[2] == name]
                require(len(candidates) == 1 and candidates[0].file_size <= 1048576,
                        "missing, duplicate or oversized archive entry "+name)
                data = archive.read(candidates[0])
                require(digest(data) == sha, "archive SHA-256 mismatch: "+name)
            target = tmp/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return pins


def index_rows(cases, oracle):
    source = {(c["id"], subset, r["id"]): r for c in cases
              for subset in ("training", "held_out") for r in c[subset]}
    seen = set()
    groups = {c["id"]: [] for c in cases}
    for e in oracle["rows"]:
        case, subset, rid = key = (e["case"], e["subset"], e["id"])
        require(key not in seen, "duplicate oracle ID "+str(key))
        seen.add(key)
        if subset != "extra":
            fixture = source.pop(key)
            require(stable(fixture["expected"]) == stable(e.get("parsed")), "fixture label drift "+str(key))
            line = fixture["line"]
        else:
            line = e["line"]
        if case == "UNSUPPORTED":
            require(e["outcome"] == "abstain", "unsupported expected outcome")
            continue
        kind = "reject_lexical" if e["groups"] is None else (
            "reject_semantic" if e["parsed"] is None else "accept")
        require(kind == e["outcome"], "contradictory oracle "+str(key))
        groups[case].append((e, line))
    require(not source and len(seen) == 91, "incomplete matrix")
    return groups


def prepare(tmp, oracle):
    # Only verified bytes in the temporary directory can provide the lab package.
    sys.path.insert(0, str(tmp))
    from log_parser_lab.__main__ import fixture
    from log_parser_lab.core import strict_json, evaluate, compile_spec, parse
    from log_parser_lab.replay import verify_record
    cases, fixture_hash = fixture()
    by_case = index_rows(cases, oracle)
    model = strict_json((tmp/"model-results-final.json").read_bytes(), 1048576)
    replay = verify_record(model)
    require(replay["verified_rows"] == 10 and replay["network_used"] is False, "model replay")
    baseline = strict_json((tmp/"baseline-results.json").read_bytes(), 1048576)
    require(baseline["fixture_sha256"] == fixture_hash and baseline["mode"] == "baseline", "baseline pin")
    records = {}
    for label, data in [("baseline", baseline), ("model", model)]:
        for r in data["cases"]:
            arm = label + str(r["repeat"]) if label == "model" else label
            key = (arm,r["case_id"])
            require(key not in records, "duplicate proposal")
            records[key] = r
    jobs, abstentions = [], []
    for arm in ARMS:
        for c in cases:
            cid = c["id"]
            stored = records.pop((arm,cid))
            obj = c["baseline"] if arm == "baseline" else strict_json(stored["raw_model_output"])
            result = evaluate(obj, c)
            require(stable(result) == stable(stored["result"]), f"{arm}/{cid} stored evidence mismatch")
            require(result["operational_approval"] is False, "unexpected approval")
            if cid == "UNSUPPORTED":
                require(result["decision"] == "CORRECT_ABSTENTION" and
                        result.get("java_regex_draft") is None and result.get("capture_groups") is None,
                        "abstention required")
                abstentions.append(arm)
                continue
            require(result["decision"] == "REVIEW_DRAFT", f"{arm}/{cid} unapproved draft")
            fields = oracle["fields"][cid]
            expected_map = {k:i for i,k in enumerate(fields,1)}
            require(stable(result["capture_groups"]) == stable(expected_map), f"{arm}/{cid} group map")
            compiled = compile_spec(result["spec"], c["contract"])
            draft = compiled[2]
            require(draft == result["java_regex_draft"] and draft.startswith(r"\A") and
                    draft.endswith(r"\z") and compiled[1].groups == len(fields), "draft/anchor mismatch")
            # The saved model text is never executed or forwarded to the JVM.
            job = dict(arm=arm, case=cid, draft=draft, capture_groups=expected_map, rows=[])
            for e, line in by_case[cid]:
                match = compiled[1].fullmatch(line)
                py = dict(groups=list(match.groups()) if match else None, parsed=parse(compiled,line))
                job["rows"].append((e, line, py))
            jobs.append(job)
    require(not records and len(jobs) == 12 and abstentions == list(ARMS), "incomplete proposal coverage")
    return jobs, replay, abstentions


def java_results(tmp, jobs):
    frames = []
    for job in jobs:
        frames.append("P\t"+job["case"]+"\t"+b64(job["draft"]))
        for e, line, _ in job["rows"]:
            frames.append("R\t"+e["id"]+"\t"+b64(line))
    out, _ = child(["java","-Dfile.encoding=UTF-8","PatternProbe.java"], tmp,
                   ("\n".join(frames)+"\n").encode("ascii"))
    require(len(out) == len(frames)+1, "JVM response count")
    label, version, vm = out[0].split("\t")
    require(label == "JVM", "bad JVM header")
    replies = iter(out[1:])
    rows = []
    for job in jobs:
        cid = job["case"]
        fields = list(job["capture_groups"])
        n = len(fields)
        require(next(replies).split("\t") == ["P",cid,str(n)], cid+" Java group count")
        for e, line, py in job["rows"]:
            f = next(replies).split("\t")
            require(f[:2] == ["R",e["id"]] and f[2] in ("N","L","A"), "bad JVM response ID")
            require(len(f) == 3+{"N":0,"L":n,"A":2*n}[f[2]], "bad JVM field count")
            raw = None if f[2]=="N" else [un64(v) for v in f[3:3+n]]
            parsed = None if f[2]!="A" else dict(zip(fields,map(typed,f[3+n:]),strict=True))
            actual = dict(groups=raw,parsed=parsed)
            errors = differences(e, py, actual)
            rows.append(dict(arm=job["arm"], case=cid, subset=e["subset"], id=e["id"],
                             outcome=e["outcome"], reason=e["reason"], line_sha256=digest(line.encode()),
                             python=py, java=actual, errors=errors))
    return {"version":un64(version),"vm":un64(vm)}, rows


def differences(expected, py, java):
    errors = []
    for key in ("groups","parsed"):
        for name, obj in (("python",py),("java",java)):
            if stable(obj[key]) != stable(expected[key]):
                errors.append(name+"."+key+" != oracle")
        if stable(py[key]) != stable(java[key]):
            errors.append(key+" engine disagreement")
    return errors


def summarize(rows):
    summary = {}
    for arm in ARMS:
        summary[arm] = {}
        for part, counts in [("held_out",(16,9,23)),("training",(8,0,0)),("extra",(7,10,13))]:
            group = [r for r in rows if r["arm"] == arm and r["subset"] == part]
            positives = [r for r in group if r["outcome"] == "accept"]
            negatives = [r for r in group if r["outcome"] != "accept"]
            sem = [r for r in group if r["outcome"] == "reject_semantic"]
            require((len(positives),len(sem),len(negatives)-len(sem)) == counts, "oracle subset count")
            s = dict(rows=len(group), errors=sum(bool(r["errors"]) for r in group),
                     positive=len(positives), negative=len(negatives),
                     expected_semantic_rejects=[r["case"]+"/"+r["id"] for r in sem])
            for engine in ("java","python"):
                s[engine] = dict(
                    lexical_matches=sum(r[engine]["groups"] is not None for r in group),
                    lexical_negative_matches=sum(r[engine]["groups"] is not None for r in negatives),
                    captured_values=sum(len(r[engine]["groups"] or []) for r in group),
                    semantic_positive_matches=sum(r[engine]["parsed"] is not None for r in positives),
                    semantic_false_positives=sum(r[engine]["parsed"] is not None for r in negatives),
                    positive_fields=sum(len(r[engine]["parsed"] or {}) for r in positives))
            summary[arm][part] = s
    return summary


def run(repo, tmp):
    require(sys.version_info >= (3,12), "need Python 3.12+")
    pins = snapshot(repo, tmp)
    oracle = json.loads((tmp/"expected.json").read_bytes())
    _, stderr = child([sys.executable,"-B","-W","error","-m","unittest","discover","-s","tests","-v"],tmp)
    tests = re.search(r"Ran (\d+) tests? in ", stderr)
    require(tests and int(tests[1]) == pins["upstream_tests"] >= 33 and stderr.strip().endswith("OK"),
            "unexpected upstream test count or incomplete test suite")
    jobs, replay, abstentions = prepare(tmp, oracle)
    jvm, rows = java_results(tmp, jobs)
    stats = summarize(rows)
    drafts = [{k:v for k,v in j.items() if k!="rows"} for j in jobs]
    body = dict(pins=pins, upstream_tests=int(tests[1]), replay=replay, abstentions=abstentions,
                patterns=drafts, distinct_patterns=len({j["draft"] for j in jobs}),
                summary=stats, observations=rows)
    ok = not any(r["errors"] for r in rows)
    return dict(status="PASS" if ok else "FAIL", dsm="NOT_TESTED", operational_approval=False,
                commit=os.environ.get("GITHUB_SHA"),
                environment=dict(os=platform.system(),arch=platform.machine(),python=platform.python_version(),
                                 jvm=jvm, hkt=datetime.now(HKT).isoformat(timespec="seconds")),
                payload_sha256=digest(stable(body).encode()), payload=body)


def default_out(repo, kit=KIT):
    name = "result-" + platform.system()+"-"+datetime.now(HKT).strftime("%Y%m%d-%H%M%S-%f")+".json"
    folder = repo.parent if kit.is_relative_to(repo) else kit
    return folder / name


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--out",type=Path,help="new JSON outside the checkout")
    p.add_argument("--check", action="store_true", help="also verify the saved replay against the reference")
    args = p.parse_args()
    repo = args.repo.resolve(strict=True)
    out = (args.out or default_out(repo)).resolve()
    require(not out.is_relative_to(repo) and not out.exists(), "choose a new output outside the checkout")
    with TemporaryDirectory(prefix="lab-jvm-") as work:
        result = run(repo, Path(work).resolve())
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(result["status"], result["environment"], "DSM NOT_TESTED")
    print("Payload SHA-256",result["payload_sha256"])
    print("Report",ascii(str(out)))
    for r in result["payload"]["observations"]:
        if r["errors"]:
            print(r["arm"],r["case"],r["id"],r["errors"])
    print("Baseline held_out",stable(result["payload"]["summary"]["baseline"]["held_out"]))
    if result["status"] != "PASS":
        return 1
    if args.check:
        child_output, _ = child([sys.executable, "-I", "-B", str(KIT/"check.py"), str(out)], KIT)
        print(*child_output, sep="\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Failure,BadZipFile,OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        print("STOP:",str(exc),file=sys.stderr)
        sys.exit(2)
