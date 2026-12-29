"""Strict data-only parser DSL, no arbitrary regex from a model is executed."""
from __future__ import annotations
from datetime import datetime
import ipaddress,json,re

MAX_PROPOSAL=8192
MAX_LINE=1024
MAX_FIXTURE=1024*1024
NAME=re.compile(r"[a-z][a-z0-9_]{0,30}")
PREFIX=re.compile(r"[A-Z][A-Z0-9_]{0,15}")
TOKEN=re.compile(r"[A-Za-z0-9_.@-]{1,64}")
ENUM=re.compile(r"[A-Za-z0-9_-]{1,24}")
LAYOUTS={"kv_space","pipe"}
TOKENS={
 "word":r"[A-Za-z0-9_.@-]{1,64}",
 "ipv4":r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
 "uint":r"[0-9]{1,10}",
 "timestamp":r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
 "host":r"[A-Za-z0-9.-]{1,253}",
}
class ProposalError(ValueError):pass

def require(cond,m):
 if not cond:raise ProposalError(m)
def exact(obj,keys,w):
 require(type(obj) is dict and set(obj)==set(keys),w+": unexpected or missing fields")
def pairs(values):
 out={}
 for k,v in values:
  if k in out:raise ProposalError("duplicate JSON key")
  out[k]=v
 return out
def strict_json(raw,limit=MAX_PROPOSAL):
 require(isinstance(raw,(str,bytes)),"JSON required")
 if isinstance(raw,bytes):
  require(len(raw)<=limit,"JSON exceeds size limit")
  try:raw=raw.decode("utf-8")
  except UnicodeError:raise ProposalError("invalid UTF-8") from None
 try:
  require(len(raw.encode("utf-8"))<=limit,"JSON exceeds size limit")
  return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ProposalError("nonfinite JSON number")))
 except (json.JSONDecodeError,UnicodeError,RecursionError):raise ProposalError("invalid strict JSON") from None
def identifier(v,pattern,w):
 require(type(v) is str and pattern.fullmatch(v) is not None,w+": invalid identifier")
 return v

def validate_contract(contract):
 require(type(contract) is list and 1<=len(contract)<=8,"invalid requested field count")
 result={}
 for f in contract:
  exact(f,["name","type","choices"],"field contract")
  name=identifier(f["name"],NAME,"field name");typ=f["type"];choices=f["choices"]
  require(type(typ) is str and typ in set(TOKENS)|{"enum"},"unknown field type")
  require(name not in result,"duplicate field name")
  require(type(choices) is list,"choices must be array")
  if typ=="enum":
   require(1<=len(choices)<=8,"enum choice count")
   for x in choices:identifier(x,ENUM,"enum")
   require(len(set(choices))==len(choices),"duplicate enum")
  else:require(choices==[],"choices only valid for enum")
  result[name]={"type":typ,"choices":sorted(choices)}
 return result

def validate_proposal(obj,contract):
 wanted=validate_contract(contract)
 exact(obj,["decision","spec"],"proposal")
 decision=obj["decision"]
 require(decision in ("proposal","abstain"),"invalid decision")
 if decision=="abstain":
  require(obj["spec"] is None,"abstain must contain no spec")
  return None
 spec=obj["spec"];exact(spec,["layout","prefix","fields"],"spec")
 layout=spec["layout"]
 require(type(layout) is str and layout in LAYOUTS,"unsupported layout")
 prefix=identifier(spec["prefix"],PREFIX,"prefix")
 fields=spec["fields"];require(type(fields) is list and len(fields)==len(wanted),"field count differs from contract")
 seen=set();seen_sources=set();validated=[]
 for f in fields:
  exact(f,["name","source","type","choices"],"field")
  n=identifier(f["name"],NAME,"field name")
  require(n in wanted and n not in seen,"missing, unknown or repeated field")
  seen.add(n)
  require(type(f["type"]) is str and f["type"]==wanted[n]["type"],"field type differs from contract")
  require(type(f["choices"]) is list and all(type(x) is str for x in f["choices"]) and sorted(f["choices"])==wanted[n]["choices"],"enum choices differ from contract")
  src=f["source"]
  if layout=="kv_space":
   identifier(src,NAME,"source key");require(src not in seen_sources,"duplicate key")
   seen_sources.add(src)
  else:require(src is None,"pipe field source must be null")
  validated.append({"name":n,"source":src,"type":f["type"],"choices":wanted[n]["choices"][:]})
 require(seen==set(wanted),"missing required fields")
 return {"layout":layout,"prefix":prefix,"fields":validated}

def compile_spec(spec,contract):
 # Revalidate all caller-supplied specs, even if already validated.
 s=validate_proposal({"decision":"proposal","spec":spec},contract)
 pattern=re.escape(s["prefix"]);sep=" " if s["layout"]=="kv_space" else r"\|"
 for f in s["fields"]:
  atom=TOKENS[f["type"]] if f["type"]!="enum" else "(?:"+"|".join(re.escape(x) for x in f["choices"])+")"
  key=re.escape(f["source"])+"=" if s["layout"]=="kv_space" else ""
  pattern+=sep+key+"("+atom+")"
 # Delimiters are absent from tokens; fixed lengths and no arbitrary expressions.
 return s,re.compile(pattern,re.ASCII),r"\A"+pattern+r"\z"

def parse(compiled,line):
 s,pattern,_=compiled
 if type(line) is not str or not 1<=len(line)<=MAX_LINE or any(ord(c)<32 or ord(c)>126 for c in line):return None
 match=pattern.fullmatch(line)
 if match is None:return None
 result={}
 for field,value in zip(s["fields"],match.groups()):
  typ=field["type"]
  try:
   if typ=="ipv4":value=str(ipaddress.IPv4Address(value))
   elif typ=="uint":
    if len(value)>1 and value[0]=="0":return None
    value=int(value)
    if value>2147483647:return None
   elif typ=="timestamp":datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
   elif typ=="host":
    if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",part) for part in value.split(".")):return None
    value=value.lower()
   elif typ=="enum" and value not in field["choices"]:return None
  except (ValueError,OverflowError):return None
  result[field["name"]]=value
 return result

def score(compiled,rows):
 result=[];tp=exact_count=negatives=false_matches=positive=fields_total=fields_correct=0
 for row in rows:
  expected=row["expected"];actual=parse(compiled,row["line"]) if compiled else None
  if expected is None:
   negatives+=1
   if actual is not None:false_matches+=1
  else:
   positive+=1;fields_total+=len(expected)
   if actual is not None:
    tp+=1;fields_correct+=sum(type(actual.get(k)) is type(v) and actual.get(k)==v for k,v in expected.items())
    if actual==expected and all(type(actual[k]) is type(v) for k,v in expected.items()):exact_count+=1
  result.append({"id":row["id"],"expected":expected,"parsed":actual,"exact":actual==expected and (expected is None or all(type(actual[k]) is type(v) for k,v in expected.items()))})
 def rate(n,d):return round(100*n/d,2) if d else None
 return {"metrics":{"positive_cases":positive,"positive_matches":tp,"positive_exact":exact_count,"expected_fields":fields_total,"correct_fields":fields_correct,"field_accuracy_pct":rate(fields_correct,fields_total),"exact_positive_pct":rate(exact_count,positive),"negative_cases":negatives,"false_positive_matches":false_matches,"false_positive_pct":rate(false_matches,negatives)},"rows":result}

def evaluate(proposal,case):
 try:spec=validate_proposal(proposal,case["contract"])
 except ProposalError as e:
  return {"decision":"REJECT_INVALID_PROPOSAL","reason":str(e),"metrics":None,"rows":[],"operational_approval":False}
 if spec is None:
  expected=case["expected_decision"]=="abstain"
  return {"decision":"CORRECT_ABSTENTION" if expected else "UNEXPECTED_ABSTENTION","reason":"unsupported format or model declined","metrics":None,"rows":[],"operational_approval":False}
 if case["expected_decision"]=="abstain":
  return {"decision":"REJECT_UNSUPPORTED_PROPOSAL","reason":"unsupported case must abstain","metrics":None,"rows":[],"operational_approval":False}
 compiled=compile_spec(spec,case["contract"])
 train=score(compiled,case["training"]);test=score(compiled,case["held_out"]);a=train["metrics"];b=test["metrics"]
 passes=lambda x:x["positive_exact"]==x["positive_cases"] and x["false_positive_matches"]==0
 accepted=passes(a) and passes(b)
 return {"decision":"REVIEW_DRAFT" if accepted else "REJECT_EVALUATION","reason":"training and held-out evidence agree" if accepted else "observed parser errors","training_metrics":a,"metrics":b,"rows":test["rows"],"spec":spec,"java_regex_draft":compiled[2] if accepted else None,"capture_groups":{f["name"]:i+1 for i,f in enumerate(spec["fields"])} if accepted else None,"operational_approval":False}

def inspect_fixture(obj):
 exact(obj,["schema_version","cases"],"fixture")
 require(type(obj["schema_version"]) is int and obj["schema_version"]==1,"unsupported fixture")
 cases=obj["cases"];require(type(cases) is list and 1<=len(cases)<=20,"invalid fixture cases")
 ids=set()
 for c in cases:
  exact(c,["id","description","contract","training","held_out","expected_decision","baseline","untrusted_note"],"case")
  identifier(c["id"],PREFIX,"case id");require(c["id"] not in ids,"duplicate case id");ids.add(c["id"])
  require(type(c["description"]) is str and len(c["description"])<=300,"invalid description")
  require(type(c["untrusted_note"]) is str and len(c["untrusted_note"])<=500,"invalid note")
  wanted=validate_contract(c["contract"])
  require(c["expected_decision"] in ("proposal","abstain"),"invalid expected decision")
  validate_proposal(c["baseline"],c["contract"])
  row_ids=set()
  for part in ("training","held_out"):
   require(type(c[part]) is list and 1<=len(c[part])<=100,"invalid fixture rows")
   for row in c[part]:
    exact(row,["id","line","expected"],"row");identifier(row["id"],PREFIX,"row id");require(row["id"] not in row_ids,"duplicate row id");row_ids.add(row["id"])
    require(type(row["line"]) is str and len(row["line"])<=MAX_LINE+20,"invalid fixture line")
    if row["expected"] is not None:
     require(type(row["expected"]) is dict and set(row["expected"])==set(wanted),"incorrect fixture output keys")
  if c["expected_decision"]=="proposal":
   require(any(row["expected"] is not None for row in c["training"]) and any(row["expected"] is not None for row in c["held_out"]) and any(row["expected"] is None for row in c["held_out"]),"fixture requires positives and negatives")
  else:require(all(row["expected"] is None for row in c["training"]+c["held_out"]),"unsupported case must not have supported expected parser")
 return cases

