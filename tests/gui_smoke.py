import json
from pathlib import Path
from log_parser_lab.gui import Lab
def main():
 a=Lab();a.withdraw()
 try:
  assert a.last_result["decision"]=="REVIEW_DRAFT"
  result=json.loads(Path("model-results-final.json").read_text(encoding="utf-8"))
  raw=result["cases"][0]["raw_model_output"];a.input.delete("1.0","end");a.input.insert("1.0",raw)
  assert a.check()["decision"]=="REVIEW_DRAFT"
  a.input.delete("1.0","end");a.input.insert("1.0",'{"decision":"proposal","execute":"x"}')
  assert a.check()["decision"]=="REJECT_INVALID_PROPOSAL"
  a.current=4;a.baseline();assert a.last_result["decision"]=="CORRECT_ABSTENTION"
  print("Windows actual Tk GUI: baseline, stored real model draft, invalid JSON/schema and unsupported abstention verified.")
 finally:a.destroy()
if __name__=="__main__":main()


