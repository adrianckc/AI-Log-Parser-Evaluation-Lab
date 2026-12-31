from pathlib import Path
from playwright.sync_api import sync_playwright
import json,os
root=Path.cwd();uri=(root/'review-report.html').as_uri();results=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('BROWSER_PATH') or r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 for w,h in [(1440,900),(768,1024),(390,844)]:
  ctx=browser.new_context(viewport={"width":w,"height":h},offline=True)
  page=ctx.new_page();errs=[];remote=[]
  page.on("pageerror",lambda e:errs.append(str(e)))
  page.on("request",lambda r:remote.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.goto(uri);page.wait_for_load_state("load")
  assert page.locator("tbody tr").count()==10
  assert page.get_by_text("100.00%",exact=True).count()==1
  assert page.get_by_text("0/64",exact=True).count()==1
  assert page.get_by_text("2/2",exact=True).count()==1
  assert "no model superiority claimed" in page.locator("body").inner_text()
  dims=page.evaluate("({width:innerWidth,scroll:document.documentElement.scrollWidth})")
  assert dims["scroll"]<=dims["width"]+1,dims
  assert not remote and not errs
  page.screenshot(path=str(root/f'preview-{w}.png'),full_page=False)
  results.append({"viewport":[w,h],"proposal_rows":10,"remote_network_requests":0,"page_errors":0,"document_width":dims["scroll"]})
  ctx.close()
 browser.close()
print(json.dumps(results));(root/'browser-validation.json').write_text(json.dumps(results,indent=2),encoding="utf-8")

