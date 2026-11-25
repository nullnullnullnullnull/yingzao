"""Read saved files without calling the builder; exercise dimensional behaviour."""
import json
from build_models import App, Part, ROOT
import Mesh


def final(doc):
    visible=[o for o in doc.Objects if 'Shape' in o.PropertiesList and 'Visibility' in o.PropertiesList and o.Visibility]
    assert len(visible)==1
    return visible[0]


def inspect(doc):
    doc.recompute()
    errors=[o.Name for o in doc.Objects if 'Error' in o.State or 'Invalid' in o.State]
    assert not errors,errors
    obj=final(doc);shape=obj.Shape
    assert shape.isValid() and len(shape.Solids)==1 and shape.Solids[0].isClosed() and shape.Volume>0
    sketches=[o for o in doc.Objects if o.TypeId=='Sketcher::SketchObject']
    assert sketches and all(o.FullyConstrained for o in sketches)
    bb=shape.BoundBox
    return dict(bounds_mm=[bb.XLength,bb.YLength,bb.ZLength],volume_mm3=shape.Volume,closed_solids=1,fully_constrained_sketches=len(sketches))


def close(a,b,tol=1e-6):assert abs(a-b)<tol,(a,b)


def main():
    results=[]
    for s in json.loads((ROOT/'data/advanced-components.json').read_text()):
        ident=s['id'];doc=App.openDocument(str(ROOT/'models'/ident/f'{ident}.FCStd'));p=doc.Params
        native=inspect(doc)
        scale_key='OutputScale' if hasattr(p,'OutputScale') else 'MmPerFen'
        scale_default=getattr(p,scale_key)
        expected=[p.WidthFen,p.ThicknessFen,p.LengthFen] if s['geometry']=='pin' else [p.LengthMm,p.ThicknessMm,p.HeightMm] if scale_key=='OutputScale' else [p.LengthFen,p.ThicknessFen,p.HeightFen]
        for a,b in zip(native['bounds_mm'],expected):close(a,b*scale_default)
        cases=[]
        for key,meta in s['parameters'].items():
            for value in meta['validated_values']:
                setattr(p,key,value);row=inspect(doc)
                if key==scale_key:
                    ratio=value/scale_default
                    for a,b in zip(row['bounds_mm'],native['bounds_mm']):close(a,b*ratio)
                    close(row['volume_mm3'],native['volume_mm3']*ratio**3,1e-4)
                elif key=='RiseFen':
                    for a,b in zip(row['bounds_mm'],[p.LengthFen*p.MmPerFen,p.ThicknessFen*p.MmPerFen,p.HeightFen*p.MmPerFen]):close(a,b)
                    if value!=meta['value']:
                        assert abs(row['bounds_mm'][2]-native['bounds_mm'][2])>1
                        if s['geometry']=='shoe_wedge':assert abs(row['volume_mm3']-native['volume_mm3'])>1
                elif key=='ThicknessFen':
                    close(row['bounds_mm'][1],value*scale_default)
                elif key=='WidthFen':close(row['bounds_mm'][0],value*scale_default)
                elif key=='RidgeFen' and value!=meta['value']:assert abs(row['volume_mm3']-native['volume_mm3'])>1
                elif key=='TenonHeightMm' and value!=meta['value']:assert abs(row['volume_mm3']-native['volume_mm3'])>1
                cases.append(dict(parameter=key,value=value,**row))
            if not meta.get('expression'):setattr(p,key,meta['value'])
            doc.recompute()
        # STEP and STL checked against the authoritative saved default, in mm.
        step=Part.read(str(ROOT/'exports'/ident/f'{ident}.step'))
        assert step.isValid() and len(step.Solids)==1
        close(step.Volume,native['volume_mm3'],1e-3)
        mesh=Mesh.Mesh(str(ROOT/'exports'/ident/f'{ident}.stl'))
        assert mesh.isSolid()
        for a,b in zip([mesh.BoundBox.XLength,mesh.BoundBox.YLength,mesh.BoundBox.ZLength],native['bounds_mm']):close(a,b,2e-4)
        # Files opened/edited for tests are never saved over the source.
        App.closeDocument(doc.Name)
        results.append(dict(id=ident,freecad_version=App.Version()[:3],saved_default=native,reopened_cases=cases,step_valid=True,stl_closed=True,print_verified=False))
        print('VALIDATED',ident,flush=True)
    (ROOT/'reports/advanced-independent-validation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
