"""Windows helper: own a temporary loopback-only Ollama instance and stop it."""
from __future__ import annotations
import argparse,os,shutil,socket,subprocess,sys,time
from pathlib import Path
from .model import PORT, verify_model, unload, ModelError

def listening():
 try:
  with socket.create_connection(("127.0.0.1",PORT),timeout=.5):return True
 except OSError:return False

def main():
 p=argparse.ArgumentParser(description="Synthetic local model run. Does not download or configure Ollama globally.")
 p.add_argument("--output",type=Path,required=True);p.add_argument("--repeat",type=int,choices=(1,2,3),default=2)
 a=p.parse_args()
 if a.output.exists():p.error("new output required")
 if listening():p.error("loopback port already occupied; preserve existing service")
 exe=shutil.which("ollama")
 if not exe:p.error("installed Ollama not found")
 env=dict(os.environ,OLLAMA_HOST="127.0.0.1:"+str(PORT),OLLAMA_NO_CLOUD="1",OLLAMA_NUM_PARALLEL="1",OLLAMA_MAX_LOADED_MODELS="1")
 logs=a.output.with_suffix(".ollama.log")
 if logs.exists():p.error("fresh service log path required")
 with logs.open("xb") as out:
  proc=subprocess.Popen([exe,"serve"],env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
  print("Started owned temporary local process",proc.pid,flush=True)
  try:
   ready=False
   for _ in range(60):
    if proc.poll() is not None:raise ModelError("owned Ollama exited before readiness")
    if listening():
     try:verify_model();ready=True;break
     except ModelError:pass
    time.sleep(.5)
   if not ready:raise ModelError("owned local model readiness not verified")
   rc=subprocess.run([sys.executable,"-m","log_parser_lab","--mode","model","--authorized-local","--repeat",str(a.repeat),"--output",str(a.output)],env=env,timeout=1200).returncode
   if rc:raise ModelError("evaluation failed; check local result")
  finally:
   if proc.poll() is None:
    try:unload()
    except ModelError:pass
    proc.terminate()
    try:proc.wait(timeout=15)
    except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
   for _ in range(20):
    if not listening():break
    time.sleep(.25)
   if listening():raise ModelError("temporary port closure could not be confirmed; no unrelated process was stopped")
   print("Owned process exited; loopback port closed.",flush=True)
 return 0
if __name__=="__main__":raise SystemExit(main())

