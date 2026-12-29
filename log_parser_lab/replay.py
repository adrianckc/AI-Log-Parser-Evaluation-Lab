"""Re-evaluate saved synthetic model proposals without model or network."""
import argparse,json,sys
from pathlib import Path
from .__main__ import fixture,aggregate
from .core import strict_json,evaluate,ProposalError

def verify_record(record):
 cases,digest=fixture();index={c["id"]:c for c in cases}
 if type(record) is not dict or record.get("mode")!="model" or record.get("fixture_sha256")!=digest:raise ProposalError("model evidence/fixture mismatch")
 repeats=record.get("repeats");rows=record.get("cases")
 if type(repeats) is not int or repeats not in (1,2,3) or type(rows) is not list or len(rows)!=len(cases)*repeats:raise ProposalError("missing or excessive model evidence")
 seen=set();replayed=[]
 for r in rows:
  if type(r) is not dict or type(r.get("case_id")) is not str or r["case_id"] not in index or type(r.get("repeat")) is not int or not 1<=r["repeat"]<=repeats:raise ProposalError("invalid evidence row identity")
  key=(r["case_id"],r["repeat"])
  if key in seen:raise ProposalError("duplicate evidence row")
  seen.add(key);c=index[r["case_id"]]
  raw=r.get("raw_model_output")
  if type(raw) is not str:raise ProposalError("no retained raw model response")
  try:obj=strict_json(raw)
  except ProposalError:obj=None
  result=evaluate(obj,c)
  if result!=r.get("result") or r.get("expected_decision")!=c["expected_decision"]:raise ProposalError("stored finding differs from offline replay")
  replayed.append({"expected_decision":c["expected_decision"],"result":result})
 summary=aggregate(replayed)
 if summary!=record.get("summary"):raise ProposalError("stored aggregate differs from replay")
 return {"verified_rows":len(replayed),"fixture_sha256":digest,"summary":summary,"network_used":False}

def main(argv=None):
 p=argparse.ArgumentParser(description="Replay saved synthetic model evidence without invoking a model")
 p.add_argument("result",type=Path);a=p.parse_args(argv)
 try:
  with a.result.open("rb") as f:raw=f.read(1024*1024+1)
  r=verify_record(strict_json(raw,1024*1024));print(json.dumps(r,sort_keys=True,indent=2));return 0
 except (ProposalError,OSError) as e:print("Replay failed safely:",str(e) if isinstance(e,ProposalError) else "file error",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())

