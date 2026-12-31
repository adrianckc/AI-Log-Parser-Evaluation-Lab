"""Create an offline report from validated synthetic run evidence; no model content as markup."""
import argparse,html,json
from pathlib import Path
from .core import strict_json,ProposalError
from .replay import verify_record
from .__main__ import fixture,aggregate
from .core import evaluate

def render(base,model):
 verify_record(model)
 cases,_=fixture()
 actual=[{"expected_decision":c["expected_decision"],"result":evaluate(c["baseline"],c)} for c in cases]
 if aggregate(actual)!=base.get("summary"):raise ProposalError("baseline aggregate does not match reconstruction")
 s=model["summary"];b=base["summary"];m=s["scored_rows_only"];bm=b["scored_rows_only"]
 e=lambda v:html.escape(str(v),quote=True)
 def card(label,value,note):return f'<div class="metric"><span>{e(label)}</span><strong>{e(value)}</strong><small>{e(note)}</small></div>'
 def tr(row):return "<tr>"+''.join("<td>"+e(x)+"</td>" for x in row)+"</tr>"
 rows=[]
 for r in model["cases"]:
  item=r["result"];x=item.get("metrics") or {}
  rows.append(tr([r["case_id"],r["repeat"],item["decision"],f'{x["positive_exact"]}/{x["positive_cases"]}' if x else "—",f'{x["correct_fields"]}/{x["expected_fields"]}' if x else "—",f'{x["false_positive_matches"]}/{x["negative_cases"]}' if x else "—"]))
 sample=next((r["result"] for r in model["cases"] if r["result"]["decision"]=="REVIEW_DRAFT"),None)
 pct=lambda v: f"{v:.2f}%" if v is not None else "Not scored"
 comparison="Both were exact in this small test; no model superiority claimed." if m["field_accuracy_pct"]==100 and m["false_positive_matches"]==0 and s["supported_review_drafts"]==s["supported_attempts"] and bm["field_accuracy_pct"]==100 and bm["false_positive_matches"]==0 else "This is a limited scored comparison, not a claim of model superiority."
 return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'"><title>AI Log Parser Evaluation Lab</title><style>*{box-sizing:border-box}body{max-width:1180px;margin:0 auto;padding:30px;background:#f5f8f8;color:#17363d;font:16px/1.5 system-ui,sans-serif}h1{font-size:clamp(28px,4vw,42px);line-height:1.13;margin:8px 0 14px;color:#164d58}h2{font-size:23px;margin:26px 0 8px;color:#165764}.eyebrow{text-transform:uppercase;font-size:12px;letter-spacing:.12em;font-weight:700}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0}.metric{background:white;border:1px solid #c5d7d7;border-top:4px solid #19747e;padding:16px}.metric span,.metric small{display:block}.metric strong{font-size:36px;line-height:1.2;color:#145863}.metric small{color:#506a6f;font-size:13px}.scroll{overflow:auto;border:1px solid #cbd7da;background:white}table{width:100%;min-width:650px;border-collapse:collapse}th,td{padding:9px;text-align:left;border-bottom:1px solid #dce6e8;font-size:14px;vertical-align:top}th{background:#e3eeee}code,pre{white-space:pre-wrap;overflow-wrap:anywhere;background:white;padding:9px}pre{border:1px solid #cbd7da}footer{margin:30px 0 10px;border-top:1px solid #cbd7da;padding-top:14px;font-size:13px}@media(max-width:650px){body{padding:18px}.metrics{grid-template-columns:1fr}.metric strong{font-size:30px}}</style><main><div class="eyebrow">AI security engineering · synthetic held-out evaluation</div><h1>Can an AI-generated parser draft survive independent validation?</h1><p>Fixed grammar; local model proposes a data-only specification. Deterministic parser—not model code—validates the fields. No DSM deployment.</p><div class="metrics">'''+card("Field accuracy (model)",pct(m["field_accuracy_pct"]),f'{m["correct_fields"]}/{m["expected_fields"]} fields in scored supported tests')+card("Negative false matches",f'{m["false_positive_matches"]}/{m["negative_cases"]}',"Synthetic negative rows; repeated at fixed seed")+card("Unsupported abstentions",f'{s["correct_abstentions"]}/{s["unsupported_attempts"]}',f'{s["attempted_proposals"]} real local proposals total')+'''</div><p><strong>Independent hand-authored baseline:</strong> '''+e(f'{bm["correct_fields"]}/{bm["expected_fields"]} exact fields, {bm["false_positive_matches"]}/{bm["negative_cases"]} false matches.')+''' ''' + e(comparison) + ''' Rejected or failed proposals are counted separately.</p><h2>Per-proposal held-out results</h2><div class="scroll" tabindex="0" aria-label="Evaluation results"><table><thead><tr><th>Case</th><th>Repeat</th><th>Gate outcome</th><th>Exact positives</th><th>Fields correct</th><th>False matches</th></tr></thead><tbody>'''+''.join(rows)+'''</tbody></table></div><h2>One generated lexical regex draft</h2><p>The compiler generates this lexical pattern. The separate Windows and Linux JVM suite checks the frozen drafts. Semantic checks require additional code. QRadar DSM Editor remains untested.</p><pre>'''+e(sample["java_regex_draft"] if sample else "No accepted draft")+'''</pre><p>Capture group map: '''+e(json.dumps(sample["capture_groups"],sort_keys=True) if sample else "None")+'''</p><h2>Limitations recorded during the original model run</h2><ul>'''+''.join("<li>"+e(v)+"</li>" for v in model["limitations"])+'''</ul><footer>Actual local model: '''+e(model["model"]["tag"])+''' · deterministic offline replay checked. Synthetic fixture only. Never deploy generated content automatically.</footer></main></html>'''
def main():
 p=argparse.ArgumentParser();p.add_argument("baseline",type=Path);p.add_argument("model",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 with a.baseline.open("rb") as f:b=strict_json(f.read(1024*1024+1),1024*1024)
 with a.model.open("rb") as f:m=strict_json(f.read(1024*1024+1),1024*1024)
 h=render(b,m)
 with a.output.open("x",encoding="utf-8",newline="") as f:f.write(h)
if __name__=="__main__":main()

