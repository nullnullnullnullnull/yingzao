"""Independently reopen saved models and exercise dimensions without rebuilding."""

import json
from pathlib import Path
import sys

from build_models import App, ROOT, check
import Mesh
import Part


def main():
    results=[]
    for spec in json.loads((ROOT/"data/components.json").read_text()):
        ident=spec["id"]
        doc=App.openDocument(str(ROOT/"models"/ident/f"{ident}.FCStd"))
        visible=[o for o in doc.Objects if "Visibility" in o.PropertiesList and o.Visibility and "Shape" in o.PropertiesList]
        if len(visible)!=1:
            raise RuntimeError(f"{ident}: expected only the final shape visible")
        final=visible[0]
        rows=[]
        expected=2 if ident=="REF-003" else 1
        for scale in (1.,2.):
            doc.Params.MmPerFen=scale
            row=check(doc,final,spec,expected);row["case"]="output-scale";rows.append(row)
        # Stress dimensional edits rather than only applying a uniform scale.
        old_length=doc.Params.LengthFen
        doc.Params.LengthFen=old_length+2
        row=check(doc,final,spec,expected)
        row.update(case="length-parameter-edit",change_fen=2,historical_specification=False)
        rows.append(row)
        doc.Params.LengthFen=old_length
        doc.recompute()
        shape=Part.Shape();shape.read(str(ROOT/"exports"/ident/f"{ident}.step"))
        if not shape.isValid() or abs(shape.Volume-final.Shape.Volume)>max(1e-5,final.Shape.Volume*1e-8):
            raise RuntimeError(f"{ident}: exported STEP differs from saved source")
        mesh=Mesh.Mesh(str(ROOT/"exports"/ident/f"{ident}.stl"))
        if not mesh.isSolid():raise RuntimeError(f"{ident}: exported STL is not closed")
        results.append({"id":ident,"only_final_shape_visible":True,"parameter_checks":rows,
                        "step_volume_matches_source":True,"stl_mesh_solid":True,
                        "file_modified":False,"print_verified":False})
        App.closeDocument(doc.Name)
        print("VERIFIED",ident,flush=True)
    target=ROOT/"reports/independent-validation.json"
    target.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":main()
