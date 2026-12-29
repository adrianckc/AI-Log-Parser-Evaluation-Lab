"""Offline draft review GUI; no model or network connection inside GUI."""
import json,tkinter as tk
from tkinter import ttk,messagebox
from .__main__ import fixture
from .core import strict_json,evaluate,ProposalError

class Lab(tk.Tk):
 def __init__(self):
  super().__init__();self.title("AI Log Parser Lab — review only");self.geometry("950x640")
  self.cases,_=fixture();self.current=0
  ttk.Label(self,text="AI log parser · bounded proposal review",font=("Segoe UI",16,"bold")).pack(anchor="w",padx=12,pady=(10,4))
  ttk.Label(self,text="Offline validator. No model output is executed or deployed.").pack(anchor="w",padx=12)
  bar=ttk.Frame(self);bar.pack(fill="x",padx=12,pady=8)
  self.select=ttk.Combobox(bar,state="readonly",values=[c["id"] for c in self.cases]);self.select.current(0);self.select.pack(side="left");self.select.bind("<<ComboboxSelected>>",self.choose)
  ttk.Button(bar,text="Load baseline draft",command=self.baseline).pack(side="left",padx=8)
  ttk.Button(bar,text="Validate draft",command=self.check).pack(side="left")
  self.desc=tk.StringVar();ttk.Label(self,textvariable=self.desc,wraplength=900).pack(anchor="w",padx=12)
  pane=ttk.Panedwindow(self,orient="horizontal");pane.pack(expand=True,fill="both",padx=12,pady=10)
  left=ttk.Frame(pane);right=ttk.Frame(pane);pane.add(left,weight=1);pane.add(right,weight=1)
  ttk.Label(left,text="Draft JSON (paste local model proposal)").pack(anchor="w");self.input=tk.Text(left,wrap="word",font=("Consolas",10));self.input.pack(expand=True,fill="both")
  ttk.Label(right,text="Independent evaluation result").pack(anchor="w");self.output=tk.Text(right,wrap="word",font=("Consolas",10),state="disabled");self.output.pack(expand=True,fill="both")
  self.baseline()
 def choose(self,event=None):
  self.current=self.select.current();self.baseline()
 def baseline(self):
  c=self.cases[self.current];self.desc.set(c["description"])
  self.input.delete("1.0","end");self.input.insert("1.0",json.dumps(c["baseline"],indent=2));self.check()
 def check(self):
  try:proposal=strict_json(self.input.get("1.0","end"));r=evaluate(proposal,self.cases[self.current])
  except ProposalError:r={"decision":"REJECT_INVALID_PROPOSAL","operational_approval":False}
  self.output.configure(state="normal");self.output.delete("1.0","end")
  self.output.insert("1.0",json.dumps({k:v for k,v in r.items() if k not in ("rows","spec")},indent=2,ensure_ascii=False));self.output.configure(state="disabled")
  self.last_result=r;return r
if __name__=="__main__":Lab().mainloop()

