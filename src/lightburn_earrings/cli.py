from __future__ import annotations
import argparse,json,socket,sys
from pathlib import Path
from .core import *

UDP_OUT_PORT=19840
UDP_IN_PORT=19841
SAFE_UDP_COMMANDS={"LOADFILE","IMPORT","PING","STATUS"}
def lightburn_udp(command, host="127.0.0.1", path=None, timeout=1.0):
 if command not in SAFE_UDP_COMMANDS: raise ValueError("unsafe LightBurn UDP command refused")
 if path is not None:
  path=Path(path)
  if not path.is_file(): return {"ok":False,"command":command,"reply":None,"error":"file does not exist","path":str(path)}
  payload=f"{command}:{path.resolve()}".encode()
 else: payload=command.encode()
 inbound=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); outbound=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
 try:
  inbound.settimeout(timeout); inbound.bind(("127.0.0.1",UDP_IN_PORT)); outbound.sendto(payload,(host,UDP_OUT_PORT))
  reply=inbound.recvfrom(1024)[0].decode(errors="replace")
  return {"ok":reply=="OK","command":command,"reply":reply,"error":None if reply=="OK" else "LightBurn rejected or did not recognize command"}
 except socket.timeout: return {"ok":False,"command":command,"reply":None,"error":"timed out waiting for LightBurn UDP response"}
 except OSError as exc: return {"ok":False,"command":command,"reply":None,"error":f"UDP unavailable: {exc}"}
 finally: inbound.close(); outbound.close()
def emit(x,args,code=0):
 if args.json: print(json.dumps(x,indent=2,sort_keys=True))
 elif isinstance(x,list):
  if x and "anatomy" in x[0]:
   for e in x:
    print(e["earring"])
    for s in e["anatomy"]: print(f"  - {s['name']} ({s['kind']}, {s['operation']})")
  elif not x: print("Valid: no diagnostics.")
  else:
   for a in x: print(f"[{a.get('severity','info').upper()}] {a.get('code','')} {a.get('earring',a.get('shape',a.get('operation','')))}: {a.get('message','')}")
 else: print(x if isinstance(x,str) else json.dumps(x,indent=2))
 return code
def cmd(a):
 if a.action=="new": return project_new(a.project,a.name,a.profile)
 if a.action=="add-earring": d=load(a.project); e=earring_add(d,a.name,a.notes); save(a.project,d); return e
 if a.action=="add-shape":
  d=load(a.project); e=find_earring(d,a.earring)
  if not e: raise ValueError("earring not found")
  attrs={k:v for k,v in vars(a).items() if k in {"x","y","width","height","radius","x2","y2","points","d"} and v is not None}; s=shape_add(e,a.name,a.kind,a.operation,**attrs); save(a.project,d); return s
 if a.action=="edit-shape":
  d=load(a.project); e=find_earring(d,a.earring); s=find_shape(e,a.shape) if e else None
  if not s: raise ValueError("earring or shape not found")
  candidate=dict(s)
  for k in {"name","operation","kind","x","y","width","height","radius","x2","y2","points","d"}:
   v=getattr(a,k,None)
   if v is not None: candidate[k]=v
  original=list(e["anatomy"]); e["anatomy"]=[candidate]; errs=[x for x in diagnostics(d) if x["severity"]=="error"]; e["anatomy"]=original
  if errs: return {"edited":False,"diagnostics":errs}
  s.update(candidate); save(a.project,d); return {"edited":True,"shape":s}
 if a.action=="delete-shape":
  d=load(a.project); e=find_earring(d,a.earring); s=find_shape(e,a.shape) if e else None
  if not s: raise ValueError("earring or shape not found")
  e["anatomy"].remove(s); save(a.project,d); return {"removed":s}
 if a.action=="mockup": d=load(a.project); e=mockup_apply(d,load(a.file)); save(a.project,d); return e
 if a.action=="list": return [{"earring":e["name"],"anatomy":[{"name":s["name"],"kind":s["kind"],"operation":s["operation"]} for s in e["anatomy"]]} for e in load(a.project)["earrings"]]
 if a.action=="validate":
  found=diagnostics(load(a.project),a.profile); return {"valid":not any(x["severity"]=="error" for x in found),"diagnostics":found}
 if a.action=="build":
  d=load(a.project); errors=[x for x in diagnostics(d,a.profile) if x["severity"]=="error"]
  if errors: return {"built":False,"diagnostics":errors}
  if a.format=="lbrn2" and not a.experimental_native: raise ValueError("native .lbrn2 generation is experimental; use grouped SVG (reliable editable import) or pass --experimental-native")
  save_bytes(a.output,native_lbrn2(d) if a.format=="lbrn2" else svg(d)); return {"built":True,"output":str(Path(a.output).resolve()),"format":a.format,"note":"Grouped SVG preserves individual vector anatomy objects and earring groups when imported into LightBurn. Preview and Frame; never starts laser."}
 if a.action=="profile-add": return profile_add(a.store,a.bundle,a.name)
 if a.action=="profile-list":
  return [{"id":p.stem,"name":load(p)["name"]} for p in sorted((Path(a.store)/"profiles").glob("*.json"))]
 if a.action=="profile-show": return load(Path(a.store)/"profiles"/(a.profile+".json"))
 if a.action=="repair-scaffold":
  p=load(a.profile); return {"schema":"lightburn-repair-patch/v1","profile_sha256":p["source"]["sha256"],"diagnostic":a.diagnostic,"operations":[],"evidence_required":["LightBurn version","reproducible command"]}
 if a.action=="repair-propose":
  if not 0<=a.max_power<=100: raise ValueError("max power must be between 0 and 100")
  p=load(a.profile); return {"schema":"lightburn-repair-patch/v1","profile_sha256":p["source"]["sha256"],"diagnostic":a.diagnostic,"operations":[{"op":"replace","path":"/effective/capabilities/max_power_pct","value":a.max_power}],"evidence":{"diagnostic":a.diagnostic,"reproducible_command":a.command,"lightburn_version":a.lightburn_version},"status":"safe override proposed; agent may validate, apply, test"}
 if a.action=="repair-validate":
  patch=load(a.patch); allowed={"/effective/capabilities/max_power_pct"}; errors=[]
  if patch.get("schema")!="lightburn-repair-patch/v1" or not isinstance(patch.get("operations"),list): errors.append("expected repair schema and operations list")
  if not patch.get("profile_sha256") or not patch.get("evidence",{}).get("reproducible_command"): errors.append("profile checksum and reproducible evidence required")
  if any(o.get("op")!="replace" or o.get("path") not in allowed or not isinstance(o.get("value"),(int,float)) or not 0<=o.get("value")<=100 for o in patch.get("operations",[])): errors.append("operation outside safe 0..100 allowlist")
  return {"valid":not errors,"errors":errors}
 if a.action=="repair-apply":
  p=load(a.profile); patch=load(a.patch)
  valid=cmd(argparse.Namespace(action="repair-validate",patch=a.patch,json=True))
  if not valid["valid"] or patch.get("profile_sha256")!=p["source"]["sha256"]: raise ValueError("invalid patch, evidence, or profile checksum mismatch")
  for op in patch.get("operations",[]):
   if op.get("path")=="/effective/capabilities/max_power_pct" and isinstance(op.get("value"),(int,float)): p.setdefault("effective",{}).setdefault("capabilities",{})["max_power_pct"]=op["value"]
   else: raise ValueError("unsupported or unsafe patch operation")
  p.setdefault("overrides",[]).append({"applied_at":now(),"patch":str(Path(a.patch).resolve())}); save(a.profile,p); return {"applied":True,"profile":a.profile}
 if a.action=="repair-test":
  p=load(a.profile); return {"passed":bool(p.get("effective",{}).get("capabilities")),"profile":a.profile,"note":"Profile structure readable; run validate on a representative project next."}
 if a.action=="guide":
  topics={"workflow":"Create project; add/list earring then anatomy; validate; build grouped SVG; open new or append; Preview and Frame.","shapes":"Supported editable vectors: rect, ellipse (width/height are full dimensions), circle, line, polygon, path.","cut":"Cut is for through-cuts; engrave is surface marking. Confirm speed units with the selected profile/material.","engrave":"Engrave is surface marking; keep it assigned separately from cut for clear LightBurn layers.","profiles":"Add a profile from an immutable bundle; only local overrides change after a validated repair patch.","material":"Use a tested material preset per device. Speed is mm/s in this CLI; never infer mm/min.","preview":"Preview order and extents in LightBurn before running.","frame":"Frame with material present and ensure clearance/origin before manually running.","origin":"Confirm the LightBurn device origin and job origin; do not assume coordinates match every machine.","append":"Build SVG then use `append` to IMPORT it into the current LightBurn document; individual groups and vectors remain editable.","new":"Build SVG then use `open` to LOADFILE as a new document. If it times out with possible_modal, dismiss LightBurn's Save Project dialog and run ping; it was dispatched but not acknowledged.","repair":"Run validate --json; agent creates a checksum-bound proposal, validates it, applies safe override, then re-validates. No user XML diagnosis needed."}
  if a.topic in {"","list"}: return {"topics":sorted(topics),"official":"https://docs.lightburnsoftware.com/latest/"}
  return {"topic":a.topic,"answer":topics.get(a.topic,"Unknown topic; use guide list."),"official":"https://docs.lightburnsoftware.com/latest/"}
 if a.action=="open":
  result=lightburn_udp("LOADFILE",a.host,a.file)
  result["safety"]="Loaded only. In LightBurn, Preview and Frame before any manual laser action."
  if not result["ok"] and result.get("error")=="timed out waiting for LightBurn UDP response":
   result.update({"dispatched":True,"acknowledged":False,"possible_modal":True,"message":"LightBurn may be showing a Save Project dialog before it can reply because SVG was loaded as a new document. Dismiss the dialog, then run ping again."})
  else: result.update({"dispatched":result["ok"],"acknowledged":result["ok"],"possible_modal":False})
  return result
 if a.action=="append":
  result=lightburn_udp("IMPORT",a.host,a.file); result["safety"]="Imported only. Verify groups/anatomy, then Preview and Frame before any manual laser action."; return result
 if a.action in {"ping","status"}: return lightburn_udp(a.action.upper(),a.host)
def main(argv=None):
 if argv is None: argv=sys.argv[1:]
 # Accept --json before or after a subcommand; agents commonly append it.
 if "--json" in argv:
  argv=["--json"]+[x for x in argv if x!="--json"]
 p=argparse.ArgumentParser(prog="lightburn-earrings",description="Safe local LightBurn earring design helper (never starts laser)"); p.add_argument("--json",action="store_true"); sub=p.add_subparsers(dest="action",required=True)
 def P(n): return sub.add_parser(n)
 q=P("new");q.add_argument("project");q.add_argument("--name",required=True);q.add_argument("--profile")
 q=P("add-earring");q.add_argument("project");q.add_argument("--name",required=True);q.add_argument("--notes",default="")
 q=P("add-shape");q.add_argument("project");q.add_argument("--earring",required=True);q.add_argument("--name",required=True);q.add_argument("--kind",required=True);q.add_argument("--operation",default="cut");
 for n,t in [("x",float),("y",float),("width",float),("height",float),("radius",float),("x2",float),("y2",float),("points",str),("d",str)]: q.add_argument("--"+n,type=t)
 q=P("edit-shape");q.add_argument("project");q.add_argument("--earring",required=True);q.add_argument("--shape",required=True);q.add_argument("--name");q.add_argument("--kind");q.add_argument("--operation")
 for n,t in [("x",float),("y",float),("width",float),("height",float),("radius",float),("x2",float),("y2",float),("points",str),("d",str)]: q.add_argument("--"+n,type=t)
 q=P("delete-shape");q.add_argument("project");q.add_argument("--earring",required=True);q.add_argument("--shape",required=True)
 q=P("mockup");q.add_argument("project");q.add_argument("file")
 q=P("list");q.add_argument("project")
 q=P("validate");q.add_argument("project");q.add_argument("--profile")
 q=P("build");q.add_argument("project");q.add_argument("--format",choices=["lbrn2","svg"],default="svg");q.add_argument("--output",required=True);q.add_argument("--profile");q.add_argument("--experimental-native",action="store_true")
 q=P("profile-add");q.add_argument("--store",default=str(Path.home()/"Library/Application Support/LightBurnEarrings"));q.add_argument("bundle");q.add_argument("--name",required=True)
 q=P("profile-list");q.add_argument("--store",default=str(Path.home()/"Library/Application Support/LightBurnEarrings"))
 q=P("profile-show");q.add_argument("profile");q.add_argument("--store",default=str(Path.home()/"Library/Application Support/LightBurnEarrings"))
 q=P("repair-scaffold");q.add_argument("--profile",required=True);q.add_argument("--diagnostic",required=True)
 q=P("repair-propose");q.add_argument("--profile",required=True);q.add_argument("--diagnostic",required=True);q.add_argument("--max-power",type=float,required=True);q.add_argument("--command",default="");q.add_argument("--lightburn-version",default="unknown")
 q=P("repair-validate");q.add_argument("patch")
 q=P("repair-apply");q.add_argument("--profile",required=True);q.add_argument("patch")
 q=P("repair-test");q.add_argument("--profile",required=True)
 q=P("guide");q.add_argument("topic",nargs="?",default="")
 q=P("open");q.add_argument("file");q.add_argument("--host",default="127.0.0.1")
 q=P("append");q.add_argument("file");q.add_argument("--host",default="127.0.0.1")
 q=P("ping");q.add_argument("--host",default="127.0.0.1")
 q=P("status");q.add_argument("--host",default="127.0.0.1")
 a=p.parse_args(argv)
 try:
  r=cmd(a); has_errors=(isinstance(r,list) and any(x.get("severity")=="error" for x in r)) or (isinstance(r,dict) and (any(x.get("severity")=="error" for x in r.get("diagnostics",[])) or r.get("ok") is False)); return emit(r,a,2 if has_errors or (isinstance(r,dict) and r.get("built") is False) else 0)
 except Exception as e: return emit({"code":"LBE900","severity":"error","message":str(e)},a,2)
if __name__=="__main__": raise SystemExit(main())
