"""Independent saved-CAD validation; does not import the assembly builder."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import zipfile
from build_models import App, Part, ROOT
import AssemblyApp
import Mesh


def close_all():
    for name in list(App.listDocuments()):App.closeDocument(name)


def bounds_touch(a,b,tol=1e-6):
    return all(min(getattr(a,ax+'Max'),getattr(b,ax+'Max'))>=max(getattr(a,ax+'Min'),getattr(b,ax+'Min'))-tol for ax in 'XYZ')


def face_cache(shape):
    out=[]
    for f in shape.Faces:
        a,b,c,d=f.ParameterRange
        out.append((f,f.normalAt((a+b)/2,(c+d)/2),f.CenterOfMass,f.BoundBox))
    return out


def contact_area(faces_a,faces_b):
    area=0
    for fa,na,ca,ba in faces_a:
        for fb,nb,cb,bb in faces_b:
            if abs(na.dot(nb))<.999999 or abs((ca-cb).dot(na))>1e-5 or not bounds_touch(ba,bb):continue
            area+=fa.common(fb).Area
    return area


def open_saved(path,cfg):
    doc=App.openDocument(str(path));doc.recompute();assert doc.Assembly.TypeId=='Assembly::AssemblyObject'
    links={i['id']:doc.getObject(i['id']) for i in cfg['instances']}
    assert all(l and l.TypeId=='App::Link' and l.LinkedObject for l in links.values())
    return doc,links


def audit(doc,links,cfg,base):
    doc.recompute()
    assert not [o.Name for o in doc.Objects if 'Error' in o.State or 'Invalid' in o.State]
    shapes={k:l.Shape for k,l in links.items()};faces={k:face_cache(s) for k,s in shapes.items()}
    for k,s in shapes.items():assert s.isValid() and len(s.Solids)==1 and s.Solids[0].isClosed() and s.Volume>1e-5,k
    collisions=[];contacts=[]
    for a,b in itertools.combinations(shapes,2):
        if not bounds_touch(shapes[a].BoundBox,shapes[b].BoundBox):continue
        volume=shapes[a].common(shapes[b]).Volume
        if volume>1e-5:collisions.append(dict(a=a,b=b,volume_mm3=volume))
        area=contact_area(faces[a],faces[b])
        if area>1e-5:contacts.append(dict(a=a,b=b,area_mm2=area))
    assert not collisions,collisions
    reached={'LuDou'}
    while True:
        expanded=reached|{p['b'] for p in contacts if p['a'] in reached}|{p['a'] for p in contacts if p['b'] in reached}
        if expanded==reached:break
        reached=expanded
    assert reached==set(links),('disconnected',set(links)-reached)
    for i in cfg['instances']:
        raw=doc.getObject('Raw_'+i['id']);source=Path(raw.LinkedObject.Document.FileName).resolve()
        assert source.is_relative_to(base.resolve()),source
    compound=Part.makeCompound(list(shapes.values()));b=compound.optimalBoundingBox(False)
    stock={i['id']:doc.getObject('Raw_'+i['id']).Shape.Volume for i in cfg['instances']}
    return dict(mm_per_fen=doc.Layout.MmPerFen,instance_count=len(links),pair_tests=len(links)*(len(links)-1)//2,positive_volume_interferences=collisions,positive_area_contacts=contacts,all_connected_to_base=True,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=compound.Volume,retained_stock_fractions={k:shapes[k].Volume/v for k,v in stock.items()})


def validate(ident):
    cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());folder=ROOT/'assemblies'/ident
    actual=Counter(i['role'] for i in cfg['instances'] if not i['context']);source=cfg['source_inventory']
    assert all(actual[k]==v for k,v in source.items()) and not set(actual)-set(source)
    doc,links=open_saved(folder/f'{ident}.FCStd',cfg);assert doc.Layout.ExplodeFen==0
    cases=[]
    for scale in [1,2]:doc.Layout.MmPerFen=scale;cases.append(audit(doc,links,cfg,ROOT));print(ident,'AUDITED scale',scale,flush=True)
    for a,b in zip(cases[1]['bbox_mm'],cases[0]['bbox_mm']):assert abs(a-2*b)<1e-4
    assert abs(cases[1]['volume_mm3']-8*cases[0]['volume_mm3'])<.01
    native=Part.makeCompound([l.Shape for l in links.values()]);step=Part.read(str(folder/f'{ident}.step'))
    assert step.isValid() and len(step.Solids)==len(links) and abs(step.Volume-native.Volume)<.01
    for k,l in links.items():
        m=Mesh.Mesh(str(folder/'parts'/f'{k}.stl'));assert m.isSolid(),k
        a,b=m.BoundBox,l.Shape.optimalBoundingBox(False)
        for axis in 'XYZ':assert abs(getattr(a,axis+'Length')-getattr(b,axis+'Length'))<.002,(k,axis,getattr(a,axis+'Length'),getattr(b,axis+'Length'))
    default={k:(l.Shape.Volume,l.Shape.optimalBoundingBox(False).Center) for k,l in links.items()};close_all()
    doc,links=open_saved(folder/f'{ident}-exploded.FCStd',cfg);assert doc.Layout.ExplodeFen==cfg['exploded_step_fen']
    for i in cfg['instances']:
        shape=links[i['id']].Shape;volume,centre=default[i['id']];delta=shape.optimalBoundingBox(False).Center-centre
        assert abs(shape.Volume-volume)<1e-4,(i['id'],'machining changed during explosion')
        assert abs(delta.z-cfg['exploded_step_fen']*2*i['layer'])<1e-5
    doc.Layout.ExplodeFen=0;reassembled=audit(doc,links,cfg,ROOT);close_all()
    with tempfile.TemporaryDirectory(prefix='yingzao-complex-portable-') as directory:
        moved=Path(directory)
        for entry in json.loads((folder/'bom.json').read_text()):
            rel=Path(entry['source']);target=moved/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
        target=moved/'assemblies'/ident/f'{ident}.FCStd';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(folder/f'{ident}.FCStd',target)
        doc,links=open_saved(target,cfg);portable=audit(doc,links,cfg,moved);close_all()
    report=dict(native_assembly=True,source_inventory=source,modeled_inventory=dict(actual),context_fang_samples=sum(i['context'] for i in cfg['instances']),source_inventory_matches=True,reopened_cases=cases,bbox_mm_at_2_mm_per_fen=cases[1]['bbox_mm'],step_valid_solids=len(cfg['instances']),step_volume_matches_source=True,all_instance_stls_closed=True,exploded_file_reopens_and_can_reassemble=True,explosion_preserves_machined_geometry=True,relative_links_portable=True,moved_copy_case=portable,printed=False,historical_fidelity='Research interpretation; inventory match is not proof of historical joinery')
    (ROOT/'reports'/f'{ident}-independent-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('VERIFIED',ident,len(cfg['instances']),'solids; min retained',min(cases[1]['retained_stock_fractions'].values()),flush=True)


def validate_bundle(path):
    ident=Path(path).name.split('-FreeCAD')[0];cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text())
    with tempfile.TemporaryDirectory(prefix='yingzao-complex-zip-') as directory:
        moved=Path(directory)
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in archive.namelist());archive.extractall(moved)
        doc,links=open_saved(moved/'assemblies'/ident/f'{ident}.FCStd',cfg);audit(doc,links,cfg,moved);close_all()
    print('VERIFIED BUNDLE',ident,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--only',nargs='*');parser.add_argument('--bundle');args=parser.parse_args()
    if args.bundle:validate_bundle(args.bundle)
    else:
        for ident in args.only or ['ASM-003','ASM-004','ASM-005']:validate(ident)
