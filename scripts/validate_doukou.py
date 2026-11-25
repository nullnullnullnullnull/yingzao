"""Reopen ASM-001, verify contacts/exports, and test relative links after moving."""

import json
from pathlib import Path
import shutil
import tempfile

from build_doukou import App, Part, ROOT, OUT, audit


SUPPORTS=[("LuDou","WallGong"),("LuDou","HuaHead"),("WallGong","SanDouA"),
          ("WallGong","SanDouB"),("HuaHead","JiaoDou"),("SanDouA","WallFang"),
          ("SanDouB","WallFang"),("JiaoDou","EaveFang"),
          ("WallGong","SpacerA"),("WallGong","SpacerB")]


def close_all():
    for name in list(App.listDocuments()):App.closeDocument(name)


def open_assembly(path):
    doc=App.openDocument(str(path));doc.recompute()
    if doc.Assembly.TypeId!="Assembly::AssemblyObject":raise RuntimeError("Not a native FreeCAD assembly")
    links=[o for o in doc.Assembly.Group if o.TypeId=="App::Link"]
    if len(links)!=10 or any(o.LinkedObject is None for o in links):raise RuntimeError("Missing component links")
    return doc,links


def support_areas(links):
    by_name={o.Name:o for o in links};rows=[]
    def horizontal_faces(shape):
        faces=[]
        for face in shape.Faces:
            u0,u1,v0,v1=face.ParameterRange
            if abs(face.normalAt((u0+u1)/2,(v0+v1)/2).z)>.999999:
                faces.append(face)
        return faces
    for a,b in SUPPORTS:
        # A solid/solid boolean intentionally discards zero-volume boundary faces.
        # Intersect the faces themselves to measure shared seating area.
        area=sum(fa.common(fb).Area for fa in horizontal_faces(by_name[a].Shape) for fb in horizontal_faces(by_name[b].Shape))
        if area<1e-6:raise RuntimeError(f"{a}/{b}: no face contact")
        rows.append({"a":a,"b":b,"horizontal_contact_area_mm2":area})
    return rows


def normalized(row,base):
    for instance in row["instances"]:
        instance["source"]=str(Path(instance["source"]).resolve().relative_to(base.resolve()))
    return row


def main():
    cases=[]
    doc,links=open_assembly(OUT/"ASM-001.FCStd")
    if doc.Layout.ExplodeFen!=0:raise RuntimeError("Assembled file is exploded")
    for scale in (1.,2.):
        doc.Layout.MmPerFen=scale
        row=audit(doc,links,scale);row["support_faces"]=support_areas(links)
        cases.append(normalized(row,ROOT))
    combined=Part.makeCompound([o.Shape for o in links])
    source=Part.Shape();source.read(str(OUT/"ASM-001.step"))
    if len(source.Solids)!=10 or not source.isValid() or abs(source.Volume-combined.Volume)>combined.Volume*1e-8:
        raise RuntimeError("STEP differs from assembled source")
    box=combined.BoundBox
    bbox=[box.XLength,box.YLength,box.ZLength]
    close_all()
    exploded,links=open_assembly(OUT/"ASM-001-exploded.FCStd")
    if exploded.Layout.ExplodeFen!=18:raise RuntimeError("Missing saved exploded positions")
    if not all(o.Shape.isValid() for o in links):raise RuntimeError("Invalid exploded instance")
    exploded.Layout.ExplodeFen=0
    audit(exploded,links,2.)
    close_all()
    # Copy only native CAD dependencies to a different directory; no original docs are open.
    with tempfile.TemporaryDirectory(prefix="yingzao-asm-portability-") as directory:
        moved=Path(directory)
        for item in json.loads((OUT/"bom.json").read_text()):
            rel=Path(item["source"]);target=moved/rel;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/rel,target)
        target=moved/"assemblies/ASM-001/ASM-001.FCStd";target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(OUT/"ASM-001.FCStd",target)
        portable,links=open_assembly(target)
        row=audit(portable,links,2.)
        for o in links:
            if not Path(o.LinkedObject.Document.FileName).resolve().is_relative_to(moved.resolve()):
                raise RuntimeError(f"Portability check used {o.LinkedObject.Document.FileName} outside {moved}")
        portable_case=normalized(row,moved)
        close_all()
    report={"native_assembly":True,"reopened_cases":cases,"bbox_mm_at_2_mm_per_fen":bbox,
            "step_contains_10_valid_solids":True,"step_volume_matches_source":True,
            "exploded_file_reopens_and_can_reassemble":True,"relative_links_portable":True,
            "moved_copy_case":portable_case,"printed":False,"historical_fidelity":"research model; assumptions documented"}
    (ROOT/"reports/ASM-001-independent-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("VERIFIED ASM-001: reopened scales, 10 support faces, STEP, explosion, and moved relative links",flush=True)


if __name__=="__main__":main()
