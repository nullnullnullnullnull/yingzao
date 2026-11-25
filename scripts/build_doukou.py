"""Build ASM-001 with native FreeCAD Assembly objects and external App::Links."""

from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path

from build_models import App, Part, ROOT, box, expr, make_gong, render, subtract
import AssemblyApp
import MeshPart

CONFIG=ROOT/"data/assemblies/ASM-001.json"
OUT=ROOT/"assemblies/ASM-001"


def export_step(shape,path):
    shape.exportStep(str(path))
    # OCC emits trailing spaces in multiline STEP entities; normalize text only.
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines())+"\n")


def final_object(doc):
    if hasattr(doc,"Params") and hasattr(doc.Params,"FinalObject"):
        return doc.getObject(doc.Params.FinalObject)
    items=[o for o in doc.Objects if "Shape" in o.PropertiesList and "Visibility" in o.PropertiesList and o.Visibility]
    if len(items)!=1:raise RuntimeError(f"{doc.Name}: expected one visible result")
    return items[0]


def parameter(doc,key,value,description=""):
    doc.Params.addProperty("App::PropertyInteger" if key=="RollCount" else "App::PropertyFloat",key,"Dimensions",description)
    setattr(doc.Params,key,value)
    if key=="RollCount":doc.Params.setEditorMode(key,1)


def build_special(ident,spec,common):
    doc=App.newDocument(ident.replace("-","_"));doc.Label=f"{ident} {spec['name']} [研究专用件]"
    doc.addObject("App::FeaturePython","Params")
    p=doc.Params
    if ident=="SP-001":
        proto=next(s for s in common if s["id"]=="GONG-001")
        for key,item in proto["parameters"].items():parameter(doc,key,item["value"],item["description"])
        for key,v in spec["parameters"].items():parameter(doc,key,v,"EV-011 或专用变体假设，见构件卡")
        solid=make_gong(doc,proto)
        trim=box(doc,"RemoveInnerHead","P.LengthFen-P.InnerReachFen","P.ThicknessFen+2","P.HeightFen+2",
                 "-P.LengthFen","-P.ThicknessFen/2-1","-1")
        solid=subtract(doc,solid,trim,"SingleHead")
        for side in (-1,1):
            y="P.ThicknessFen/2-P.SideReliefDepthFen" if side==1 else "-P.ThicknessFen/2"
            relief=box(doc,f"SideRelief{'A' if side==1 else 'B'}","P.SideReliefWidthFen","P.SideReliefDepthFen",
                       "P.HeightFen-P.NotchDepthFen+1","-P.SideReliefWidthFen/2",y,"P.NotchDepthFen")
            solid=subtract(doc,solid,relief,f"Relieved{'A' if side==1 else 'B'}")
    else:
        parameter(doc,"MmPerFen",2,"展示尺度 mm/材分")
        for key,v in spec["parameters"].items():parameter(doc,key,v,"专用样段；见构件卡尺寸来源")
        solid=box(doc,"Sample","P.LengthFen","P.ThicknessFen","P.HeightFen",
                  "-P.LengthFen/2","-P.ThicknessFen/2","0")
    for key,val in [("AssetClass","不可复用的专用模型"),("Status","研究专用件；未打印验证"),
                    ("Assumptions","\n".join(spec["assumptions"]))]:
        p.addProperty("App::PropertyString",key,"Evidence");setattr(p,key,val)
    checks=[]
    for scale in (1.,2.):
        p.MmPerFen=scale;doc.recompute();shape=solid.Shape;b=shape.BoundBox
        x=p.LengthFen/2+p.InnerReachFen if ident=="SP-001" else p.LengthFen
        expected=[x*scale,p.ThicknessFen*scale,p.HeightFen*scale]
        actual=[b.XLength,b.YLength,b.ZLength]
        if not shape.isValid() or len(shape.Solids)!=1 or shape.Volume<=0 or any(abs(a-b)>1e-5 for a,b in zip(actual,expected)):
            raise RuntimeError(f"{ident}: invalid geometry or dimensions")
        checks.append({"mm_per_fen":scale,"bbox_mm":actual,"volume_mm3":shape.Volume,"valid":True})
    for obj in doc.Objects:
        if "Visibility" in obj.PropertiesList:obj.Visibility=False
    solid.Visibility=True;solid.Label=f"{ident} {spec['name']}"
    path=ROOT/"models"/ident;path.mkdir(parents=True,exist_ok=True)
    doc.recompute();doc.saveAs(str(path/f"{ident}.FCStd"))
    export=ROOT/"exports"/ident;export.mkdir(parents=True,exist_ok=True)
    export_step(solid.Shape,export/f"{ident}.step")
    mesh=MeshPart.meshFromShape(Shape=solid.Shape,LinearDeflection=.08,AngularDeflection=.2,Relative=False)
    if not mesh.isSolid():raise RuntimeError(f"{ident}: open mesh")
    mesh.write(str(export/f"{ident}.stl"))
    preview=ROOT/"previews"/ident;preview.mkdir(parents=True,exist_ok=True)
    render(solid.Shape,preview/"views.png",f"{ident} | ASM-001 special component | 2 mm/fen")
    rows=[f"# {ident} {spec['name']}","","类别：不可复用的专用模型。状态：研究专用件，未打印验证。", "",
          f"[FreeCAD 源文件]({ident}.FCStd) · [视图](../../previews/{ident}/views.png)","",
          "用途与出处见 [斗口跳选型](../../docs/assemblies/doukou-tiao-research.md)。仅为 ASM-001 当前研究变体，不替代通用标准件。", "",
          "## 参数", "", "| 参数 | 默认值 | 单位 |", "| --- | --- | --- |"]
    for key in p.PropertiesList:
        if key in ("MmPerFen",) or key.endswith("Fen") or key=="RollCount":
            unit="mm/材分" if key=="MmPerFen" else ("瓣（拓扑只读）" if key=="RollCount" else "材分")
            rows.append(f"| `{key}` | {getattr(p,key)} | {unit} |")
    rows.extend(["","参数在 FreeCAD 的 Params 属性中修改，重计算后检查。仅验证默认形制及1、2 mm/材分展示尺度，不表示历史材等。",
                 "SP-001 的 LengthFen 为72材分双头原型长度；截取后的实际长为 LengthFen/2+InnerReachFen，即默认52材分。" if ident=="SP-001" else "本件可修改样段长度，但需复查装配定位与支承。",
                 "","## 假设与限制",""]+[f"- {s}" for s in spec["assumptions"]]+["",
                 "- 本件及对应装配尚未打印，未加入制造公差。", ""])
    (path/"README.md").write_text("\n".join(rows))
    return doc,solid,checks


def loaded(part):
    path=ROOT/"models"/part/f"{part}.FCStd"
    existing=next((d for d in App.listDocuments().values() if d.FileName==str(path)),None)
    doc=existing or App.openDocument(str(path))
    return doc,final_object(doc)


def layout_property(obj,name,value=None,expression=None):
    obj.addProperty("App::PropertyFloat",name,"Layout")
    if expression is None:setattr(obj,name,value)
    else:obj.setExpression(name,expression)


def audit(doc,links,scale):
    doc.recompute();shapes={o.Name:o.Shape.copy() for o in links}
    rows=[];contacts=[];collisions=[]
    for o in links:
        shape=shapes[o.Name]
        if shape.isNull() or not shape.isValid() or shape.Volume<=0 or len(shape.Solids)!=1:
            raise RuntimeError(f"{o.Name}: invalid instance")
        b=shape.BoundBox
        rows.append({"instance":o.Name,"source":o.LinkedObject.Document.FileName,"valid":True,
                     "bbox_mm":[b.XLength,b.YLength,b.ZLength],"volume_mm3":shape.Volume})
    for a,b in itertools.combinations(links,2):
        sa,sb=shapes[a.Name],shapes[b.Name]
        v=sa.common(sb).Volume
        if v>1e-6:collisions.append({"a":a.Name,"b":b.Name,"volume_mm3":v})
        if sa.distToShape(sb)[0]<1e-6:contacts.append([a.Name,b.Name])
    if collisions:
        for link in links:
            print(link.Name,link.LinkPlacement,link.Scale,shapes[link.Name].BoundBox,flush=True)
        raise RuntimeError("Interference: "+json.dumps(collisions))
    reachable={"LuDou"}
    while True:
        expanded=reachable|{b for a,b in contacts if a in reachable}|{a for a,b in contacts if b in reachable}
        if expanded==reachable:break
        reachable=expanded
    if reachable!=set(shapes):raise RuntimeError(f"Disconnected instances: {set(shapes)-reachable}")
    # Support is geometric contact connectivity, not a structural engineering result.
    return {"mm_per_fen":scale,"instance_count":len(links),"instances":rows,
            "pair_tests":len(links)*(len(links)-1)//2,"positive_volume_interferences":collisions,
            "contacts":contacts,"all_connected_to_base":True,"print_verified":False,"load_tested":False}


def main():
    config=json.loads(CONFIG.read_text());common=json.loads((ROOT/"data/components.json").read_text())
    OUT.mkdir(parents=True,exist_ok=True)
    special_reports={}
    for part,spec in config["special_components"].items():
        doc,shape,rows=build_special(part,spec,common);special_reports[part]=rows
    sources={part:loaded(part) for part in sorted({s["part"] for s in config["instances"]})}
    doc=App.newDocument("ASM_001");doc.Label="ASM-001 斗口跳研究装配"
    # Cross-document links require both documents to have a saved pathname.
    path=OUT/"ASM-001.FCStd";doc.saveAs(str(path))
    root=doc.addObject("Assembly::AssemblyObject","Assembly");root.Label=config["name"];root.Type="Assembly"
    layout=doc.addObject("App::FeaturePython","Layout")
    for name,value in [("MmPerFen",config["mm_per_fen"]),("OuterJumpFen",config["outer_jump_fen"]),
                       ("WallDouYFen",config["wall_dou_y_fen"]),("SpacerYFen",config["spacer_y_fen"]),("ExplodeFen",0)]:
        layout_property(layout,name,value)
    refs={"LuHeightFen":("DOU-004","HeightFen"),"LuSlotDepthFen":("DOU-004","SlotDepthFen"),
          "GongHeightFen":("GONG-004","HeightFen"),"GongEyeDepthFen":("GONG-004","EyeDepthFen"),
          "HeadHeightFen":("SP-001","HeightFen"),"SanHeightFen":("DOU-001","HeightFen"),
          "SanSlotFen":("DOU-001","SlotDepthFen"),"JiaoHeightFen":("DOU-003","HeightFen"),"JiaoSlotFen":("DOU-003","SlotDepthFen")}
    for name,(part,prop) in refs.items():layout_property(layout,name,expression=f"{sources[part][0].Name}#Params.{prop}")
    for name,e in [("LuSeatFen","LuHeightFen-LuSlotDepthFen"),("GongTopFen","LuSeatFen+GongHeightFen"),
                   ("HeadTopFen","LuSeatFen+HeadHeightFen"),("SanEffectiveHeightFen","SanHeightFen-SanSlotFen"),
                   ("JiaoEffectiveHeightFen","JiaoHeightFen-JiaoSlotFen")]:layout_property(layout,name,expression=e)
    links=[]
    for spec in config["instances"]:
        source,shape=sources[spec["part"]]
        link=root.newObject("App::Link",spec["id"]);link.setLink(shape);link.Label=spec["name"]
        # Preserve the source feature's own Placement (notably centred Part::Box).
        link.LinkTransform=True
        link.LinkPlacement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,0,1),spec["rotation_z"]))
        link.setExpression("Scale",f"Layout.MmPerFen / {source.Name}#Params.MmPerFen")
        for axis,key in [("x","x"),("y","y"),("z","z")]:
            e=spec[key]
            if key=="z":e=f"({e})+Layout.ExplodeFen*{spec['layer']}"
            link.setExpression(f"LinkPlacement.Base.{axis}",f"({e})*Layout.MmPerFen")
        links.append(link)
    reports=[]
    for scale in (1.,2.):
        layout.MmPerFen=scale;reports.append(audit(doc,links,scale))
    doc.recompute();doc.save()
    shapes=[link.Shape for link in links];combined=Part.makeCompound(shapes)
    export_step(combined,OUT/"ASM-001.step")
    preview=ROOT/"previews/ASM-001";preview.mkdir(parents=True,exist_ok=True)
    render(combined,preview/"assembled.png","ASM-001 | Doukou tiao | 2 mm/fen")
    layout.ExplodeFen=config["exploded_step_fen"];doc.recompute()
    exploded=Part.makeCompound([link.Shape for link in links])
    render(exploded,preview/"exploded.png","ASM-001 | Exploded by layer | 2 mm/fen")
    doc.saveAs(str(OUT/"ASM-001-exploded.FCStd"))
    bom=[]
    for part,count in Counter(s["part"] for s in config["instances"]).items():
        source,_=sources[part];filename=Path(source.FileName)
        bom.append({"part":part,"quantity":count,"class":"standard" if part.startswith(("DOU","GONG")) else "special",
                    "source":str(filename.relative_to(ROOT)),"sha256":hashlib.sha256(filename.read_bytes()).hexdigest(),
                    "instances":[s["id"] for s in config["instances"] if s["part"]==part]})
    (OUT/"bom.json").write_text(json.dumps(bom,ensure_ascii=False,indent=2)+"\n")
    for r in reports:
        for i in r["instances"]:i["source"]=str(Path(i["source"]).relative_to(ROOT))
    (ROOT/"reports/ASM-001-validation.json").write_text(json.dumps({"freecad_version":App.Version()[:3],
           "special_components":special_reports,"assembled_cases":reports},ensure_ascii=False,indent=2)+"\n")
    for name in list(App.listDocuments()):App.closeDocument(name)
    print("BUILT ASM-001: 10 linked instances; two scales; no positive-volume interference",flush=True)


if __name__=="__main__":main()
