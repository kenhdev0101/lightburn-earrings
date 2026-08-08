from __future__ import annotations
import json, os, shutil, hashlib, uuid
from pathlib import Path
from datetime import datetime, timezone
from xml.etree.ElementTree import Element, SubElement, tostring

def point_pairs(value):
    """Parse SVG-style `x,y x,y` points without accepting malformed geometry."""
    try:
        pairs=[tuple(float(n) for n in pair.split(",")) for pair in str(value).split()]
    except ValueError: return []
    return pairs if pairs and all(len(pair)==2 for pair in pairs) else []

def now(): return datetime.now(timezone.utc).isoformat()
def ident(): return str(uuid.uuid4())
def load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)
def save(path, data):
    path=Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): shutil.copy2(path, path.with_suffix(path.suffix+".bak"))
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    os.replace(tmp,path)
def save_bytes(path, data):
    path=Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): shutil.copy2(path,path.with_suffix(path.suffix+".bak"))
    tmp=path.with_suffix(path.suffix+".tmp"); tmp.write_bytes(data); os.replace(tmp,path)
def project_new(path, name, profile=None):
    d={"schema":"lightburn-earrings/v1","name":name,"created_at":now(),"profile":profile,
       "earrings":[],"operations":[{"id":"cut","name":"Cut","kind":"cut","color":"#000000","speed_mm_s":15,"power_pct":60,"passes":1},{"id":"engrave","name":"Engrave","kind":"engrave","color":"#0000ff","speed_mm_s":150,"power_pct":20,"passes":1}],"repair_history":[]}
    save(path,d); return d
def earring_add(d,name,notes=""):
    e={"id":ident(),"name":name,"notes":notes,"anatomy":[]}; d["earrings"].append(e); return e
def find_earring(d,key):
    return next((x for x in d["earrings"] if x["id"]==key or x["name"]==key),None)
def find_shape(e,key): return next((x for x in e["anatomy"] if x["id"]==key or x["name"]==key),None)
def shape_add(e,name,kind,operation="cut", **attrs):
    s={"id":ident(),"name":name,"kind":kind,"operation":operation,"x":float(attrs.pop("x",0)),"y":float(attrs.pop("y",0)),**attrs}; e["anatomy"].append(s); return s
def mockup_apply(d, mock):
    """First-class structured mockup: {earring, notes?, anatomy:[{name,kind,operation,...}]}."""
    if not isinstance(mock,dict) or not mock.get("earring") or not isinstance(mock.get("anatomy"),list): raise ValueError("mockup requires earring and anatomy list")
    e=earring_add(d,mock["earring"],mock.get("notes",""))
    for item in mock["anatomy"]:
        if not all(k in item for k in ("name","kind")): raise ValueError("each anatomy item requires name and kind")
        a=dict(item); name=a.pop("name"); kind=a.pop("kind"); op=a.pop("operation","cut"); shape_add(e,name,kind,op,**a)
    return e
def diagnostics(d, profile=None):
    out=[]; ops={o["id"] for o in d["operations"]}
    for e in d["earrings"]:
      if not e["anatomy"]: out.append({"code":"LBE101","severity":"warning","earring":e["name"],"message":"Earring has no anatomy shapes."})
      for s in e["anatomy"]:
       if s["operation"] not in ops: out.append({"code":"LBE201","severity":"error","shape":s["name"],"message":"Shape references an unknown cut/engrave operation."})
       if s["kind"] not in {"rect","ellipse","circle","line","polygon","path"}: out.append({"code":"LBE202","severity":"error","shape":s["name"],"message":"Unsupported native LightBurn primitive."})
       if s["kind"] in {"rect","ellipse"} and (float(s.get("width",0))<=0 or float(s.get("height",0))<=0): out.append({"code":"LBE203","severity":"error","shape":s["name"],"message":"Shape width and height must be positive."})
       if s["kind"]=="circle" and float(s.get("radius",0))<=0: out.append({"code":"LBE204","severity":"error","shape":s["name"],"message":"Circle radius must be positive."})
       if s["kind"]=="polygon":
        pts=point_pairs(s.get("points", ""))
        if len(pts)<3 or len(set(pts))<3: out.append({"code":"LBE205","severity":"error","shape":s["name"],"message":"Polygon needs at least three distinct x,y point pairs."})
        elif abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts))))<0.000001: out.append({"code":"LBE206","severity":"error","shape":s["name"],"message":"Polygon is degenerate (zero area)."})
    if profile:
      p=load(profile); caps=p.get("effective",p).get("capabilities",{})
      for o in d["operations"]:
       if o["power_pct"]>caps.get("max_power_pct",100): out.append({"code":"LBE301","severity":"error","operation":o["name"],"message":"Power exceeds profile capability.","suggested_patch":"adjust max_power_pct or operation power"})
    return out
def profile_add(store, bundle, name):
    raw=Path(bundle).read_bytes(); pid=name.lower().replace(" ","-"); profile_dir=Path(store)/"profiles"; profile_dir.mkdir(parents=True,exist_ok=True)
    copied=profile_dir/(pid+Path(bundle).suffix); save_bytes(copied,raw)
    p={"schema":"lightburn-profile/v1","id":pid,"name":name,"source":{"original_path":str(Path(bundle).resolve()),"stored_path":str(copied.resolve()),"sha256":hashlib.sha256(raw).hexdigest()},"effective":{"capabilities":{"max_power_pct":100}},"overrides":[]}
    save(Path(store)/"profiles"/(pid+".json"),p); return p
def native_lbrn2(d):
    """EXPERIMENTAL only: no public LightBurn project schema guarantees this writer."""
    root=Element("LightBurnProject",{"AppVersion":"LightBurn Earrings 0.1","FormatVersion":"0.1"})
    cuts=SubElement(root,"CutSettings")
    for o in d["operations"]: SubElement(cuts,"CutSetting",{"id":o["id"],"Name":o["name"],"Type":o["kind"],"Color":o["color"],"Speed":str(o["speed_mm_s"]),"Power":str(o["power_pct"]),"Passes":str(o["passes"])})
    shapes=SubElement(root,"Shapes")
    for e in d["earrings"]:
      g=SubElement(shapes,"Shape",{"Type":"Group","Name":e["name"],"EarringId":e["id"]})
      for s in e["anatomy"]:
       attrs={"Type":s["kind"],"Name":s["name"],"ShapeId":s["id"],"CutIndex":s["operation"],"X":str(s["x"]),"Y":str(s["y"])}
       for k in ("width","height","radius","x2","y2","points","d"): 
        if k in s: attrs[k.title()]=str(s[k])
       SubElement(g,"Shape",attrs)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n'+tostring(root,encoding="utf-8")
def _shape_bounds(s):
 k=s["kind"]; x=float(s.get("x",0)); y=float(s.get("y",0))
 if k=="rect": return x,y,x+float(s["width"]),y+float(s["height"])
 if k=="ellipse": return x-float(s["width"])/2,y-float(s["height"])/2,x+float(s["width"])/2,y+float(s["height"])/2
 if k=="circle": r=float(s["radius"]); return x-r,y-r,x+r,y+r
 if k=="line": return min(x,float(s["x2"])),min(y,float(s["y2"])),max(x,float(s["x2"])),max(y,float(s["y2"]))
 if k=="polygon":
  pts=point_pairs(s.get("points","")); return min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)
 return x,y,x,y
def svg(d):
 all_shapes=[s for e in d["earrings"] for s in e["anatomy"]]
 bounds=[_shape_bounds(s) for s in all_shapes if s["kind"]!="path"] or [(0,0,1,1)]
 min_x=min(b[0] for b in bounds); min_y=min(b[1] for b in bounds); max_x=max(b[2] for b in bounds); max_y=max(b[3] for b in bounds)
 width=max(max_x-min_x,1); height=max(max_y-min_y,1)
 # LightBurn's SVG import uses a Y-up work area; invert only the editable earring groups.
 root=Element("svg",{"xmlns":"http://www.w3.org/2000/svg","version":"1.1","width":f"{width:g}mm","height":f"{height:g}mm","viewBox":f"{min_x:g} {-max_y:g} {width:g} {height:g}"})
 colors={o["id"]:o["color"] for o in d["operations"]}
 for e in d["earrings"]:
  g=SubElement(root,"g",{"id":e["id"],"data-earring":e["name"],"transform":"scale(1,-1)"})
  SubElement(g,"title").text=e["name"]
  for s in e["anatomy"]:
   a={"id":s["id"],"data-anatomy":s["name"],"fill":"none","stroke":colors.get(s["operation"],"#000")}
   k=s["kind"]
   if k=="rect": a.update(x=str(s["x"]),y=str(s["y"]),width=str(s["width"]),height=str(s["height"])); SubElement(g,"rect",a)
   elif k in {"ellipse","circle"}: a.update(cx=str(s["x"]),cy=str(s["y"])); a.update(({"rx":str(float(s["width"])/2),"ry":str(float(s["height"])/2)} if k=="ellipse" else {"r":str(s["radius"])})); SubElement(g,k,a)
   elif k=="line": a.update(x1=str(s["x"]),y1=str(s["y"]),x2=str(s["x2"]),y2=str(s["y2"])); SubElement(g,"line",a)
   elif k=="polygon": a["points"]=s["points"]; SubElement(g,"polygon",a)
   else: a["d"]=s.get("d", ""); SubElement(g,"path",a)
 return b'<?xml version="1.0" encoding="UTF-8"?>\n'+tostring(root,encoding="utf-8")
