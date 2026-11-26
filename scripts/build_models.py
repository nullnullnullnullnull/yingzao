"""Create the first research set with native, editable FreeCAD features.

Run with FreeCAD's bundled Python; see models/README.md.
No FeaturePython geometry proxies or third-party CAD engines are used.
"""

import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FREECAD_LIB = os.environ.get("YINGZAO_FREECAD_LIB", "/Applications/FreeCAD.app/Contents/Resources/lib")
sys.path.insert(0, FREECAD_LIB)
import FreeCAD as App
import Part
import Sketcher

VERSION = "0.1.0"


def value(doc, expression):
    return float(eval(expression, {"__builtins__": {}}, {"P": doc.Params}))


def expr(obj, prop, expression):
    obj.setExpression(prop, expression.replace("P.", "Params."))


def rect(doc, name, length, width, z):
    return profile(doc, name, [
        (f"-({length})/2", f"-({width})/2"),
        (f"({length})/2", f"-({width})/2"),
        (f"({length})/2", f"({width})/2"),
        (f"-({length})/2", f"({width})/2"),
    ], z=z)


def profile(doc, name, points, z="0", vertical=False):
    """Fully constrained polygon; every nonzero coordinate has an expression."""
    sketch = doc.addObject("Sketcher::SketchObject", name)
    coords = [(value(doc, x) * doc.Params.MmPerFen,
               value(doc, y) * doc.Params.MmPerFen) for x, y in points]
    for i, (x, y) in enumerate(coords):
        q = coords[(i + 1) % len(coords)]
        sketch.addGeometry(Part.LineSegment(App.Vector(x, y, 0), App.Vector(q[0], q[1], 0)), False)
    for i, ((x, y), (xe, ye)) in enumerate(zip(coords, points)):
        sketch.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % len(coords), 1))
        for axis, v, e in [("X", x, xe), ("Y", y, ye)]:
            idx = sketch.addConstraint(Sketcher.Constraint("Distance" + axis, i, 1, v))
            if abs(v) > 1e-10:
                expr(sketch, f"Constraints[{idx}]", f"({e}) * P.MmPerFen")
    if vertical:
        sketch.Placement.Rotation = App.Rotation(App.Vector(1, 0, 0), 90)
        expr(sketch, "Placement.Base.y", "P.ThicknessFen * P.MmPerFen / 2")
    else:
        expr(sketch, "Placement.Base.z", f"({z}) * P.MmPerFen")
    doc.recompute()
    if not sketch.FullyConstrained:
        raise RuntimeError(f"{name}: sketch is not fully constrained")
    return sketch


def box(doc, name, length, width, height, x, y, z):
    obj = doc.addObject("Part::Box", name)
    for prop, e in [("Length", length), ("Width", width), ("Height", height),
                    ("Placement.Base.x", x), ("Placement.Base.y", y), ("Placement.Base.z", z)]:
        expr(obj, prop, f"({e}) * P.MmPerFen")
    doc.recompute()
    return obj


def subtract(doc, base, tool, name):
    obj = doc.addObject("Part::Cut", name)
    obj.Base, obj.Tool, obj.Refine = base, tool, True
    doc.recompute()
    return obj


def fuse(doc, shapes, name):
    obj = doc.addObject("Part::MultiFuse", name)
    obj.Shapes, obj.Refine = shapes, True
    doc.recompute()
    return obj


def make_reference(doc, spec):
    base = box(doc, "MaterialSample", "P.LengthFen", "P.ThicknessFen", "P.HeightFen",
               "-P.LengthFen/2", "-P.ThicknessFen/2", "0")
    if spec["id"] != "REF-003":
        return base
    top = box(doc, "QiSample", "P.LengthFen", "P.QiWidthFen", "P.QiHeightFen",
              "-P.LengthFen/2", "-P.QiWidthFen/2", "P.HeightFen")
    # A compound is a proportion illustration, not a building assembly.
    obj = doc.addObject("Part::Compound", "ProportionIllustration")
    obj.Links = [base, top]
    doc.recompute()
    return obj


def make_dou(doc, spec):
    bottom = rect(doc, "BottomSection", "P.LengthFen-2*P.InsetFen", "P.WidthFen-2*P.InsetFen", "0")
    shoulder = rect(doc, "ShoulderSection", "P.LengthFen", "P.WidthFen", "P.SlopeHeightFen")
    lower = doc.addObject("Part::Loft", "PlanarChiDraft")
    lower.Sections, lower.Solid, lower.Ruled = [bottom, shoulder], True, True
    upper = box(doc, "UpperBlank", "P.LengthFen", "P.WidthFen", "P.HeightFen-P.SlopeHeightFen",
                "-P.LengthFen/2", "-P.WidthFen/2", "P.SlopeHeightFen")
    solid = fuse(doc, [lower, upper], "DouBlank")
    # Orientation is explicit and provisional; cardinal X/Y is not a building orientation.
    along_x = spec["slot_axis"] == "X" or spec.get("cross_slot", False)
    if along_x:
        tool = box(doc, "SlotAlongX", "P.LengthFen+2", "P.SlotWidthFen", "P.SlotDepthFen+1",
                   "-P.LengthFen/2-1", "-P.SlotWidthFen/2", "P.HeightFen-P.SlotDepthFen")
        solid = subtract(doc, solid, tool, "CutSlotX")
    if spec["slot_axis"] == "Y" or spec.get("cross_slot", False):
        tool = box(doc, "SlotAlongY", "P.SlotWidthFen", "P.WidthFen+2", "P.SlotDepthFen+1",
                   "-P.SlotWidthFen/2", "-P.WidthFen/2-1", "P.HeightFen-P.SlotDepthFen")
        solid = subtract(doc, solid, tool, "CutSlotY")
    return solid


def make_gong(doc, spec):
    n = int(doc.Params.RollCount)
    # This quadratic sampling is a documented draft assumption, not a reconstructed
    # historical juansha algorithm. Replace after plate/section research.
    right = [("P.LengthFen/2-P.RollStepFen*%d" % i,
              "P.RollDropFen*%.12g" % ((1 - i / n) ** 2)) for i in range(n + 1)]
    points = [("-P.LengthFen/2", "P.HeightFen"), ("P.LengthFen/2", "P.HeightFen")]
    points += right
    points += [(f"-({x})", z) for x, z in reversed(right)]
    section = profile(doc, "GongSideProfile", points, vertical=True)
    solid = doc.addObject("Part::Extrusion", "GongBlank")
    solid.Base, solid.DirMode, solid.Solid = section, "Normal", True
    expr(solid, "LengthFwd", "P.ThicknessFen * P.MmPerFen")
    doc.recompute()
    # Seats at centre/ends and the eye widths are provisional, declared in each card.
    for side in [1, -1]:
        x = "P.CentreSeatFen/2" if side == 1 else "-P.LengthFen/2+P.EndSeatFen"
        tool = box(doc, f"Eye{'Right' if side == 1 else 'Left'}",
                   "P.LengthFen/2-P.EndSeatFen-P.CentreSeatFen/2", "P.ThicknessFen+2",
                   "P.EyeDepthFen+1", x, "-P.ThicknessFen/2-1", "P.HeightFen-P.EyeDepthFen")
        solid = subtract(doc, solid, tool, f"CutEye{'Right' if side == 1 else 'Left'}")
    if spec["id"] == "GONG-001":
        tool = box(doc, "BottomNotch", "P.NotchWidthFen", "P.ThicknessFen+2", "P.NotchDepthFen+1",
                   "-P.NotchWidthFen/2", "-P.ThicknessFen/2-1", "-1")
    else:
        tool = box(doc, "TopNotch", "P.NotchWidthFen", "P.ThicknessFen+2", "P.NotchDepthFen+1",
                   "-P.NotchWidthFen/2", "-P.ThicknessFen/2-1", "P.HeightFen-P.NotchDepthFen")
    return subtract(doc, solid, tool, "NotchedGong")


def check(doc, final, spec, expected_solids):
    doc.recompute()
    failures = [f"{o.Name}: {o.State}" for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    if failures:
        raise RuntimeError("; ".join(failures))
    shape = final.Shape
    if shape.isNull() or not shape.isValid() or shape.Volume <= 0 or len(shape.Solids) != expected_solids:
        raise RuntimeError(f"{spec['id']}: invalid shape/solid count")
    if not all(s.isClosed() for s in shape.Solids):
        raise RuntimeError(f"{spec['id']}: open solid")
    p = doc.Params
    bb = shape.BoundBox
    target = [p.LengthFen, getattr(p, "WidthFen", getattr(p, "ThicknessFen", 0)), p.HeightFen]
    if spec["id"] == "REF-003":
        target[2] += p.QiHeightFen
    actual = [bb.XLength, bb.YLength, bb.ZLength]
    if any(abs(a-b*p.MmPerFen) > 1e-5 for a,b in zip(actual,target)):
        raise RuntimeError(f"{spec['id']}: bbox mismatch {actual} != {target}")
    return {"mm_per_fen": p.MmPerFen, "bbox_mm": actual, "volume_mm3": shape.Volume,
            "valid_brep": True, "closed_solids": expected_solids,
            "fully_constrained_sketches": all(o.FullyConstrained for o in doc.Objects if o.TypeId == "Sketcher::SketchObject")}


def render(shape, target, title):
    """Project FreeCAD tessellation; drawing only, no independent 3D geometry."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    import numpy as np
    verts, faces = shape.tessellate(0.15)
    vertices = np.array([[v.x, v.y, v.z] for v in verts])
    centre = (vertices.max(axis=0) + vertices.min(axis=0)) / 2
    vertices -= centre
    fig, axs = plt.subplots(2, 2, figsize=(12, 8), facecolor="#f5f2eb")
    views = [("ISOMETRIC", (1,-1,0.8)), ("FRONT X/Z", (0,-1,0)),
             ("TOP X/Y", (0,0,1)), ("SIDE Y/Z", (1,0,0))]
    for ax, (label, direction) in zip(axs.flat, views):
        d = np.array(direction, dtype=float); d /= np.linalg.norm(d)
        up = np.array([0.,0.,1.]) if label != "TOP X/Y" else np.array([0.,1.,0.])
        u = np.cross(up,d); u /= np.linalg.norm(u); v = np.cross(d,u)
        projected = vertices @ np.array([u,v]).T
        light = np.array([-0.4,-0.6,1.]); light /= np.linalg.norm(light)
        visible = []
        for face in shape.Faces:
            u0,u1,v0,v1=face.ParameterRange
            normal=face.normalAt((u0+u1)/2,(v0+v1)/2)
            norm=np.array([normal.x,normal.y,normal.z])
            if norm @ d <= 1e-8:continue
            c=face.CenterOfMass
            visible.append((np.array([c.x,c.y,c.z]) @ d,face,norm))
        for layer,(_,face,norm) in enumerate(sorted(visible,key=lambda item:item[0])):
            vv,ff=face.tessellate(0.15)
            vv=(np.array([[q.x,q.y,q.z] for q in vv])-centre) @ np.array([u,v]).T
            shade=0.63+0.3*max(0,norm@light)
            ax.add_collection(PolyCollection([vv[list(f)] for f in ff],facecolors=[np.array([0.76,0.52,0.29])*shade],
                                             edgecolors="none",antialiaseds=False,zorder=2*layer))
            for edge in face.Edges:
                pts=edge.discretize(Deflection=0.12)
                a=(np.array([[q.x,q.y,q.z] for q in pts])-centre) @ np.array([u,v]).T
                ax.plot(a[:,0],a[:,1],color="#4b3526",lw=0.55,zorder=2*layer+1)
        span = max(np.ptp(projected,axis=0).max(),1)*0.6
        mid = (projected.max(axis=0)+projected.min(axis=0))/2
        ax.set_xlim(mid[0]-span,mid[0]+span); ax.set_ylim(mid[1]-span,mid[1]+span)
        ax.set_aspect("equal");ax.axis("off");ax.set_facecolor("#f5f2eb")
        ax.set_title(label,fontsize=10,color="#6a6258")
    fig.suptitle(title,fontsize=16,color="#302b25")
    fig.text(.5,.02,"RESEARCH DRAFT | FreeCAD geometry | mm | Planar face projection, not a dimensioned drawing",ha="center",fontsize=9,color="#756b5e")
    fig.tight_layout(rect=[0,.04,1,.95]);fig.savefig(target,dpi=150);plt.close(fig)


def card(spec):
    lines = [f"# {spec['id']} {spec['name']}", "", f"模型版本：{VERSION}；状态：{spec['status']}。尚未打印验证。", "",
             f"资产类别：{spec['asset_class']}。工具：FreeCAD；源文件：[{spec['id']}.FCStd]({spec['id']}.FCStd)。", "",
             f"依据：{spec['evidence']}；扫描页：{spec['source_pages']}。页码详见 [扫描核验记录](../../docs/scan-review.md)。", "",
             "## 参数与规格", "", "在 FreeCAD 模型树中选择 `Params` 修改数据属性，然后重计算。原生草图和布尔特征不依赖生成脚本即可重计算。", "",
             "| 参数 | 默认值 | 单位 | 含义 / 依据 |", "| --- | --- | --- | --- |"]
    for key, entry in spec["parameters"].items():
        lines.append(f"| `{key}` | {entry['value']} | {entry['unit']} | {entry['description']} |")
    lines += ["", "已验证展示规格：S（1 mm/材分）、M（2 mm/材分，保存默认值）。这两种是输出尺度，不是不同历史材等；不声称已完成八等材规格。",
              "参数有效范围：本轮只承诺数据表中的默认形制参数及 S/M 输出尺度。任意修改长宽、槽口、卷杀等参数后必须重新检查几何有效性；不能将其自动解释为有文献依据的新规格。",
              "", "## 轴向", "", spec["axes"], "", "## 推定与省略", ""]
    lines += [f"- {note}" for note in spec["assumptions"]]
    lines += ["", "## 输出与检查", "",
              f"- [三视图与等轴图](../../previews/{spec['id']}/views.png)。由 FreeCAD 几何投影生成，不是正式尺寸工程图。",
              f"- [STEP](../../exports/{spec['id']}/{spec['id']}.step)、[STL](../../exports/{spec['id']}/{spec['id']}.stl) 均为研究展示输出；STL 采用毫米。",
              "- 源文件保存后重新打开，检查 S/M 尺度重计算、外包尺寸、正体积、BRep 有效性、封闭实体数及草图完全约束。",
              "- 数字检查只验证当前假设下的几何与参数行为，不代表历史形制已经定稿。", ""]
    return "\n".join(lines)


def build(spec):
    from parameter_rules import validate_parameters
    validate_parameters(spec)
    ident = spec["id"]
    if spec.get("shared_template"):
        from shared_templates import rebuild_variant
        return rebuild_variant(ident)
    doc = App.newDocument(ident.replace("-","_"))
    doc.Label = f"{ident} {spec['name']} [研究草模]"
    p = doc.addObject("App::FeaturePython", "Params")
    p.Label = "Params - 参数（材分 / 展示尺度）"
    for key, entry in spec["parameters"].items():
        p.addProperty("App::PropertyInteger" if key == "RollCount" else "App::PropertyFloat",key,"Dimensions",entry["description"])
        setattr(p,key,entry["value"])
        if key == "RollCount":
            p.setEditorMode(key, 1)  # Topology is fixed per named historical type.
    for key, text in [("ComponentID",ident),("ModelVersion",VERSION),("Status",spec["status"]),
                      ("Evidence",spec["evidence"]),("Assumptions","\n".join(spec["assumptions"])),
                      ("AssetClass",spec["asset_class"])]:
        p.addProperty("App::PropertyString",key,"Evidence");setattr(p,key,text)
    final = {"reference":make_reference,"dou":make_dou,"gong":make_gong}[spec["kind"]](doc,spec)
    final.Label = f"{ident} {spec['name']} - 研究草模"
    expected = 2 if ident=="REF-003" else 1
    rows = []
    for scale in (1.,2.):
        p.MmPerFen=scale
        rows.append(check(doc,final,spec,expected))
    for obj in doc.Objects:
        if "Visibility" in obj.PropertiesList:
            obj.Visibility=False
    final.Visibility=True
    folder=ROOT/"models"/ident;folder.mkdir(parents=True,exist_ok=True)
    path=folder/f"{ident}.FCStd"
    doc.recompute();doc.saveAs(str(path));name=doc.Name;final_name=final.Name
    App.closeDocument(name)
    doc=App.openDocument(str(path));final=doc.getObject(final_name)
    # Reopening is essential: no custom geometry proxy is available here.
    for scale in (1.,2.):
        doc.Params.MmPerFen=scale
        row=check(doc,final,spec,expected);row["reopened"]=True;rows.append(row)
    out=ROOT/"exports"/ident;out.mkdir(parents=True,exist_ok=True)
    final.Shape.exportStep(str(out/f"{ident}.step"))
    import MeshPart
    mesh=MeshPart.meshFromShape(Shape=final.Shape,LinearDeflection=0.08,AngularDeflection=0.2,Relative=False)
    if not mesh.isSolid():
        raise RuntimeError(f"{ident}: STL mesh is not solid")
    mesh.write(str(out/f"{ident}.stl"))
    preview=ROOT/"previews"/ident;preview.mkdir(parents=True,exist_ok=True)
    render(final.Shape,preview/"views.png",f"{ident} | {spec['english']} | 2 mm/fen")
    (folder/"README.md").write_text(card(spec),encoding="utf-8")
    App.closeDocument(doc.Name)
    return {"id":ident,"status":spec["status"],"freecad_version":App.Version()[:3],"checks":rows,
            "stl_mesh_solid":True,"historical_fidelity":"research draft; assumptions in component card", "print_verified":False}


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--only",nargs="*")
    args=parser.parse_args()
    specs=json.loads((ROOT/"data/components.json").read_text())
    if args.only:
        unknown=set(args.only)-{s["id"] for s in specs}
        if unknown:raise ValueError(f"Unknown component IDs: {unknown}")
    from parameter_rules import validate_parameters
    for spec in specs:
        if not args.only or spec["id"] in args.only:validate_parameters(spec)
    report=[]
    for spec in specs:
        if args.only and spec["id"] not in args.only:continue
        report.append(build(spec));print("BUILT",spec["id"],flush=True)
    target=ROOT/"reports";target.mkdir(exist_ok=True)
    name="validation.json" if not args.only else "validation-subset.json"
    (target/name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
