import copy,json,unittest
from pathlib import Path
from log_parser_lab.replay import verify_record
from log_parser_lab.core import ProposalError
BASE=Path(__file__).resolve().parents[1]
def final_result():
 return json.loads((BASE/"model-results-final.json").read_text(encoding="utf-8"))
class ReplayTests(unittest.TestCase):
 def test_actual_saved_model_evidence_replay(self):
  r=verify_record(final_result())
  self.assertEqual(r["verified_rows"],10)
  self.assertEqual(r["summary"]["supported_review_drafts"],8)
  self.assertFalse(r["network_used"])
 def test_tampered_per_case_result_rejected(self):
  r=final_result();r["cases"][0]["result"]["operational_approval"]=True
  with self.assertRaises(ProposalError):verify_record(r)
 def test_tampered_aggregate_rejected(self):
  r=final_result();r["summary"]["scored_rows_only"]["correct_fields"]=999
  with self.assertRaises(ProposalError):verify_record(r)
 def test_duplicate_case_rejected(self):
  r=final_result();r["cases"][1]=copy.deepcopy(r["cases"][0])
  with self.assertRaises(ProposalError):verify_record(r)
 def test_wrong_fixture_rejected(self):
  r=final_result();r["fixture_sha256"]="wrong"
  with self.assertRaises(ProposalError):verify_record(r)
if __name__=="__main__":unittest.main()

