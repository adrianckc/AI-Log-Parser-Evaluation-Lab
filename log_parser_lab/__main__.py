"""Evaluate a frozen synthetic case matrix. Baseline is the offline default."""
import argparse,hashlib,json,sys
from pathlib import Path
from .core import strict_json,inspect_fixture,evaluate,ProposalError,MAX_FIXTURE
from .model import FIXTURE_SHA,verify_model,infer,ModelError,prompt

def fixture():
 p=Path(__file__).resolve().parents[1]/"examples/frozen_cases.json"
 with p.open("rb") as f:raw=f.read(MAX_FIXTURE+1)
 digest=hashlib.sha256(raw).hexdigest()
 if digest!=FIXTURE_SHA:raise ProposalError("frozen synthetic fixture digest mismatch")
 return inspect_fixture(strict_json(raw,MAX_FIXTURE)),digest

def aggregate(rows):
 evaluated=[r for r in rows if r["result"].get("metrics") is not None]
 totals={k:sum(r["result"]["metrics"][k] for r in evaluated) for k in ("positive_cases","positive_matches","positive_exact","expected_fields","correct_fields","negative_cases","false_positive_matches")}
 def rate(num,den):return round(100*num/den,2) if den else None
 totals.update(field_accuracy_pct=rate(totals["correct_fields"],totals["expected_fields"]),exact_positive_pct=rate(totals["positive_exact"],totals["positive_cases"]),false_positive_pct=rate(totals["false_positive_matches"],totals["negative_cases"]))
 return {"attempted_proposals":len(rows),"supported_attempts":sum(r["expected_decision"]=="proposal" for r in rows),"scored_supported_attempts":len(evaluated),"supported_review_drafts":sum(r["result"]["decision"]=="REVIEW_DRAFT" for r in rows),"unsupported_attempts":sum(r["expected_decision"]=="abstain" for r in rows),"correct_abstentions":sum(r["result"]["decision"]=="CORRECT_ABSTENTION" for r in rows),"rejected_or_unavailable":sum(r["result"]["decision"] not in ("REVIEW_DRAFT","CORRECT_ABSTENTION") for r in rows),"scored_rows_only":totals,"operational_approvals":0}

def unavailable():
 return {"decision":"MODEL_UNAVAILABLE","reason":"local model call failed safely","metrics":None,"rows":[],"operational_approval":False}

def completion(rows):
 missing=sum(r["result"]["decision"]=="MODEL_UNAVAILABLE" for r in rows)
 return "COMPLETE" if missing == 0 else "FAILED" if missing == len(rows) else "PARTIAL"

def exit_code(status):
 return {"COMPLETE":0,"PARTIAL":1,"FAILED":2}[status]

def run(mode,repeats=1):
 cases,digest=fixture();identity=verify_model() if mode=="model" else None
 rows=[]
 for repeat in range(repeats):
  for c in cases:
   raw=None;measurement=None
   try:
    if mode=="baseline":obj=c["baseline"]
    else:
     raw,measurement=infer(c)
     try:obj=strict_json(raw)
     except ProposalError:obj=None
    result=evaluate(obj,c)
   except ModelError:
    result=unavailable()
   rows.append({"case_id":c["id"],"expected_decision":c["expected_decision"],"repeat":repeat+1,"raw_model_output":raw,"measurement":measurement,"result":result})
   print(c["id"],repeat+1,result["decision"],file=sys.stderr,flush=True)
 return {"schema_version":2,"status":completion(rows),"mode":mode,"fixture_sha256":digest,"repeats":repeats,"model":identity,"summary":aggregate(rows),"cases":rows,"limitations":["Only two bounded synthetic grammars; no arbitrary regex evaluated.","Held-out examples are acceptance evidence, not production generalization.","Field and false-positive rates cover scored supported cases only; rejected or missing proposals are counted separately.","This Python run checks semantic types. Run the separate JVM suite to verify lexical captures. QRadar DSM Editor remains untested.","No system changes or operational approval."]}

def main(argv=None):
 p=argparse.ArgumentParser(description="Synthetic AI parser proposal evaluation")
 p.add_argument("--mode",choices=("baseline","model"),default="baseline")
 p.add_argument("--authorized-local",action="store_true")
 p.add_argument("--repeat",type=int,choices=(1,2,3),default=1)
 p.add_argument("--output",required=True,type=Path)
 a=p.parse_args(argv)
 if a.mode=="model" and not a.authorized_local:p.error("actual local model evaluation requires --authorized-local")
 try:
  if a.output.exists():raise ProposalError("new output path required")
  report=run(a.mode,a.repeat)
  with a.output.open("x",encoding="utf-8",newline="") as f:f.write(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
  print(json.dumps(report["summary"],indent=2))
  print(report["status"],file=sys.stderr)
  return exit_code(report["status"])
 except (ModelError,ProposalError,OSError) as e:
  print("Evaluation stopped safely:",str(e) if not isinstance(e,OSError) else "file operation failed",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())

