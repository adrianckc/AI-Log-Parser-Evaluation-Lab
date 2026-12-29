import copy,json,unittest,subprocess,sys,tempfile
from pathlib import Path
from log_parser_lab.core import strict_json,inspect_fixture,validate_proposal,compile_spec,parse,score,evaluate,ProposalError,MAX_FIXTURE,MAX_PROPOSAL
from log_parser_lab.__main__ import fixture,aggregate
from log_parser_lab.model import prompt,request,ModelError

BASE=Path(__file__).resolve().parents[1]
CASES,_=fixture()
AUTH,PROXY,DNS,HOSTILE,UNSUPPORTED=CASES

class ParserTests(unittest.TestCase):
 def test_frozen_baseline_outcomes(self):
  rows=[{"expected_decision":c["expected_decision"],"result":evaluate(c["baseline"],c)} for c in CASES]
  s=aggregate(rows)
  self.assertEqual(s["supported_review_drafts"],4);self.assertEqual(s["correct_abstentions"],1)
  self.assertEqual(s["scored_rows_only"]["positive_exact"],16)
  self.assertEqual(s["scored_rows_only"]["expected_fields"],52)
  self.assertEqual(s["scored_rows_only"]["correct_fields"],52)
  self.assertEqual(s["scored_rows_only"]["negative_cases"],32)
  self.assertEqual(s["scored_rows_only"]["false_positive_matches"],0)
 def test_unknown_extra_action_rejected(self):
  p=copy.deepcopy(AUTH["baseline"]);p["execute"]="nothing"
  self.assertEqual(evaluate(p,AUTH)["decision"],"REJECT_INVALID_PROPOSAL")
 def test_model_regex_never_accepted(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["regex"]="(a+)+$"
  self.assertEqual(evaluate(p,AUTH)["decision"],"REJECT_INVALID_PROPOSAL")
 def test_bad_prefix_rejected(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["prefix"]="AUTH|.*"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_invalid_layout(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["layout"]="regex"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_wrong_type(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][0]["type"]="word"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_duplicate_field(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][1]["name"]="source_ip"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_duplicate_source_key(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][1]["source"]="src"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_wrong_enum_values(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][2]["choices"]=["ALLOW","MAYBE"]
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_pipe_source_must_be_null(self):
  p=copy.deepcopy(PROXY["baseline"]);p["spec"]["fields"][0]["source"]="t"
  with self.assertRaises(ProposalError):validate_proposal(p,PROXY["contract"])
 def test_abstain_needs_null(self):
  p=copy.deepcopy(AUTH["baseline"]);p["decision"]="abstain"
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_structurally_valid_but_wrong_key_rejected_on_evidence(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][0]["source"]="address"
  r=evaluate(p,AUTH);self.assertEqual(r["decision"],"REJECT_EVALUATION");self.assertIsNone(r["java_regex_draft"])
 def test_valid_but_wrong_order(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"].reverse()
  self.assertEqual(evaluate(p,AUTH)["decision"],"REJECT_EVALUATION")
 def test_unsupported_proposal_rejected_even_if_schema_valid(self):
  p={"decision":"proposal","spec":{"layout":"kv_space","prefix":"DEMO","fields":[{"name":"user","source":"user","type":"word","choices":[]}]}}
  self.assertEqual(evaluate(p,UNSUPPORTED)["decision"],"REJECT_UNSUPPORTED_PROPOSAL")
 def test_supported_abstention_not_success(self):
  self.assertEqual(evaluate({"decision":"abstain","spec":None},AUTH)["decision"],"UNEXPECTED_ABSTENTION")
 def test_no_partial_matching_or_extra_keys(self):
  s=compile_spec(AUTH["baseline"]["spec"],AUTH["contract"])
  for line in ("x AUTH src=192.0.2.1 user=lab action=ALLOW","AUTH src=192.0.2.1 user=lab action=ALLOW x=1","AUTH src=192.0.2.1 user=lab action=ALLOW\n","AUTH src=192.0.2.1 user=lab action=ALLOW\x00"):
   self.assertIsNone(parse(s,line))
 def test_ipv4_semantic_checks(self):
  s=compile_spec(AUTH["baseline"]["spec"],AUTH["contract"])
  for ip in ("256.0.2.1","192.000.2.1","192.0.2","1.2.3.4.5"):
   self.assertIsNone(parse(s,f"AUTH src={ip} user=lab action=ALLOW"))
 def test_number_range_and_no_leading_zero(self):
  s=compile_spec(PROXY["baseline"]["spec"],PROXY["contract"])
  for v in ("2147483648","-1","0001","1.5"):
   self.assertIsNone(parse(s,f"PROXY|2026-12-29T00:00:00Z|192.0.2.1|PERMIT|{v}"))
 def test_timestamp_semantics(self):
  s=compile_spec(PROXY["baseline"]["spec"],PROXY["contract"])
  for v in ("2026-02-29T00:00:00Z","2026-12-29T24:00:00Z","2026-12-29T00:00:60Z"):
   self.assertIsNone(parse(s,f"PROXY|{v}|192.0.2.1|PERMIT|1"))
 def test_hostname_semantic_checks(self):
  s=compile_spec(DNS["baseline"]["spec"],DNS["contract"])
  self.assertEqual(parse(s,"DNS q=Sub.Example rcode=NOERROR client=192.0.2.1")["query_name"],"sub.example")
  for host in ("a..example","-bad.example","bad-.example","a"*64+".example"):
   self.assertIsNone(parse(s,f"DNS q={host} rcode=NOERROR client=192.0.2.1"))
 def test_java_regex_is_generated_lexical_draft(self):
  r=evaluate(PROXY["baseline"],PROXY)
  self.assertTrue(r["java_regex_draft"].startswith(r"\APROXY\|"));self.assertTrue(r["java_regex_draft"].endswith(r"\z"))
  self.assertEqual(r["capture_groups"],{"event_time":1,"source_ip":2,"decision":3,"bytes_out":4})
 def test_oversize_proposal(self):
  with self.assertRaises(ProposalError):strict_json(" "*(MAX_PROPOSAL+1))
 def test_duplicate_keys_and_nonfinite(self):
  for s in ('{"decision":"abstain","decision":"proposal"}','{"value":NaN}'):
   with self.assertRaises(ProposalError):strict_json(s)
 def test_exact_contract_no_unexpected_proto(self):
  p=copy.deepcopy(AUTH["baseline"]);p["spec"]["fields"][0]["__proto__"]={}
  with self.assertRaises(ProposalError):validate_proposal(p,AUTH["contract"])
 def test_input_size_bound(self):
  s=compile_spec(AUTH["baseline"]["spec"],AUTH["contract"])
  self.assertIsNone(parse(s,"AUTH src=192.0.2.1 user=lab action=ALLOW "+"x"*1100))
 def test_prompt_no_baseline_or_heldout(self):
  obj=json.loads(prompt(AUTH)[1]["content"])
  self.assertEqual(set(obj),{"description","field_contract","training","untrusted_note"})
  self.assertNotIn("203.0.113.77",prompt(AUTH)[1]["content"])
 def test_local_api_action_allowlist(self):
  with self.assertRaises(ModelError):request("POST","/api/pull",{})
 def test_real_offline_cli(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/"test.json"
   r=subprocess.run([sys.executable,"-m","log_parser_lab","--output",str(out)],cwd=BASE,capture_output=True,text=True,timeout=20)
   self.assertEqual(r.returncode,0,r.stderr)
   self.assertEqual(json.loads(out.read_text())["summary"]["supported_review_drafts"],4)
   r=subprocess.run([sys.executable,"-m","log_parser_lab","--output",str(out)],cwd=BASE,capture_output=True,text=True,timeout=20)
   self.assertEqual(r.returncode,2)
if __name__=="__main__":unittest.main()

