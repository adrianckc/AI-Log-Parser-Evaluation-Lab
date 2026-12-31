"""Create an offline report from validated synthetic run evidence; no model content as markup."""
import argparse,html,json,sys
from pathlib import Path
from .core import ProposalError
from .replay import verify_record, read_record
from .__main__ import exit_code, completion

def exact_run(run):
    s = run["summary"]
    m = s["scored_rows_only"]
    return (run["status"] == "COMPLETE" and s["rejected_or_unavailable"] == 0
            and s["supported_review_drafts"] == s["scored_supported_attempts"] == s["supported_attempts"]
            and s["correct_abstentions"] == s["unsupported_attempts"]
            and m["positive_exact"] == m["positive_cases"] > 0
            and m["correct_fields"] == m["expected_fields"] > 0
            and m["false_positive_matches"] == 0 and m["negative_cases"] > 0)

def render(base,model):
 baseline=verify_record(base,mode="baseline")
 run=verify_record(model)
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
 comparison=("Both were exact in this small test (no model superiority claimed)."
             if exact_run(baseline) and exact_run(run)
             else "The evaluation has incomplete or unsuccessful cases. Review each outcome below.")
 status=f'Model run: {run["status"]}. Responses replayed: {run["verified_rows"]}/{s["attempted_proposals"]}. Unavailable: {run["unavailable_rows"]}. Rejected: {s["rejected_or_unavailable"]-run["unavailable_rows"]}.'
 return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'"><title>AI Log Parser Evaluation Lab</title><style>*{box-sizing:border-box}body{max-width:1180px;margin:0 auto;padding:30px;background:#f5f8f8;color:#17363d;font:16px/1.5 system-ui,sans-serif}h1{font-size:clamp(28px,4vw,42px);line-height:1.13;margin:8px 0 14px;color:#164d58}h2{font-size:23px;margin:26px 0 8px;color:#165764}.eyebrow{text-transform:uppercase;font-size:12px;letter-spacing:.12em;font-weight:700}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0}.metric{background:white;border:1px solid #c5d7d7;border-top:4px solid #19747e;padding:16px}.metric span,.metric small{display:block}.metric strong{font-size:36px;line-height:1.2;color:#145863}.metric small{color:#506a6f;font-size:13px}.scroll{overflow:auto;border:1px solid #cbd7da;background:white}table{width:100%;min-width:650px;border-collapse:collapse}th,td{padding:9px;text-align:left;border-bottom:1px solid #dce6e8;font-size:14px;vertical-align:top}th{background:#e3eeee}code,pre{white-space:pre-wrap;overflow-wrap:anywhere;background:white;padding:9px}pre{border:1px solid #cbd7da}footer{margin:30px 0 10px;border-top:1px solid #cbd7da;padding-top:14px;font-size:13px}@media(max-width:650px){body{padding:18px}.metrics{grid-template-columns:1fr}.metric strong{font-size:30px}}</style><main><div class="eyebrow">AI security engineering · synthetic held-out evaluation</div><h1>Can an AI-generated parser draft survive independent validation?</h1><p>Fixed grammar; local model proposes a data-only specification. Deterministic parser—not model code—validates the fields. No DSM deployment.</p><div class="metrics">'''+card("Field accuracy (model)",pct(m["field_accuracy_pct"]),f'{m["correct_fields"]}/{m["expected_fields"]} fields in scored supported tests')+card("Semantic false matches",(f'{m["false_positive_matches"]}/{m["negative_cases"]}' if m['negative_cases'] else 'Not scored'),"Scored synthetic negatives after semantic checks")+card("Unsupported abstentions",f'{s["correct_abstentions"]}/{s["unsupported_attempts"]}',f'{s["attempted_proposals"]} scheduled model calls')+'''</div><p><strong>Independent hand-authored baseline:</strong> '''+e(f'{bm["correct_fields"]}/{bm["expected_fields"]} exact fields, {bm["false_positive_matches"]}/{bm["negative_cases"]} false matches.')+''' ''' + e(comparison) + ''' '''+e(status)+'''</p><h2>Per-proposal held-out results</h2><div class="scroll" tabindex="0" aria-label="Evaluation results"><table><thead><tr><th>Case</th><th>Repeat</th><th>Gate outcome</th><th>Exact positives</th><th>Fields correct</th><th>False matches</th></tr></thead><tbody>'''+''.join(rows)+'''</tbody></table></div><h2>One generated lexical regex draft</h2><p>The separate Windows and Linux JVM suite checks the frozen drafts. Semantic checks require additional code. QRadar DSM Editor remains untested.</p><pre>'''+e(sample["java_regex_draft"] if sample else "No accepted draft")+'''</pre><p>Capture group map: '''+e(json.dumps(sample["capture_groups"],sort_keys=True) if sample else "None")+'''</p><h2>Limitations recorded during the original model run</h2><ul>'''+''.join("<li>"+e(v)+"</li>" for v in model["limitations"])+'''</ul><footer>Recorded model tag: '''+e(model["model"]["tag"])+''' · Recorded settings checked. Offline replay cannot authenticate the model origin. Synthetic fixture only. Never deploy generated content automatically.</footer></main></html>'''
def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        model = read_record(args.model)
        page = render(read_record(args.baseline), model)
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            stream.write(page)
        return exit_code(completion(model["cases"]))
    except (ValueError, OSError, RecursionError) as exc:
        print("Report failed:", str(exc) if isinstance(exc, ProposalError) else "invalid file or output", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
