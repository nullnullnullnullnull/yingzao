"""Reopen and independently verify ASM-002 contacts, dimensions and portability."""
import argparse
import zipfile
import itertools
import json
from pathlib import Path
import shutil
import tempfile
from build_models import App, Part, ROOT
import AssemblyApp

IDENT='ASM-002';OUT=ROOT/'assemblies'/IDENT
PAIRS=[('LowerDou','Shoe'),('Shoe','UpperAng'),('UpperAng','UpperDou'),('UpperDou','CrossGong')]


def close_all():
    for name in list(App.listDocuments()):App.closeDocument(name)


def open_node(path):
    doc=App.openDocument(str(path));doc.recompute()
    assert doc.Assembly.TypeId=='Assembly::AssemblyObject'
    links={o.Name:o for o in doc.Assembly.Group if o.TypeId=='App::Link'}
    assert len(links)==5 and all(o.LinkedObject for o in links.values())
    return doc,links


def check(doc,links):
    doc.recompute();scale=doc.Layout.MmPerFen
    shapes={k:l.Shape for k,l in links.items()}
    for k,l in links.items():
        sh=shapes[k];assert sh.isValid() and sh.Volume>0 and len(sh.Solids)==1 and sh.Solids[0].isClosed(),k
        assert not any('Invalid' in o.State or 'Error' in o.State for o in l.LinkedObject.Document.Objects)
    collisions=[]
    for a,b in itertools.combinations(shapes,2):
        vol=shapes[a].common(shapes[b]).Volume
        if vol>1e-6:collisions.append(dict(a=a,b=b,volume_mm3=vol))
    assert not collisions,collisions
    contacts=[]
    for a,b in PAIRS:
        area=sum(fa.common(fb).Area for fa in shapes[a].Faces for fb in shapes[b].Faces)
        assert area>1e-5,(a,b,'no area contact')
        contacts.append(dict(a=a,b=b,contact_area_mm2=area))
    upper=links['UpperAng'].LinkedObject.Document.Params
    shoe=links['Shoe'].LinkedObject.Document.Params
    for k in ['FirstJumpFen','SecondJumpFen','RiseFen','RunFen','LowerHalfFen','UpperHalfFen','SeatFloorFen','BeamDepthFen','ThicknessFen']:
        assert abs(getattr(upper,k)-getattr(shoe,k))<1e-8,(k,'mismatched node parameters')
    # Named centres and actual bound-box edge of the source are checked separately.
    assert abs(links['LowerDou'].LinkPlacement.Base.x/scale-25)<1e-7
    assert abs(links['UpperDou'].LinkPlacement.Base.x/scale-47)<1e-7
    tip=shapes['UpperAng'].BoundBox.XMax
    bb=shapes['UpperDou'].BoundBox
    bottom=[f for f in shapes['UpperDou'].Faces if abs(f.BoundBox.ZMin-bb.ZMin)<1e-6 and f.BoundBox.ZLength<1e-6]
    bottom_edge=max(f.BoundBox.XMax for f in bottom)
    assert abs((tip-bottom_edge)/scale-6)<1e-6,('head six',tip,bottom_edge)
    compound=Part.makeCompound(list(shapes.values()));b=compound.BoundBox
    return dict(mm_per_fen=scale,rise_fen=upper.RiseFen,instance_count=5,pair_tests=10,positive_volume_interferences=collisions,support_faces=contacts,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=compound.Volume,all_connected_to_base=True)


def main():
    doc,links=open_node(OUT/f'{IDENT}.FCStd');assert doc.Layout.ExplodeFen==0
    cases=[]
    for rise in [25,30]:
        for name in ['UpperAng','Shoe']:
            source=links[name].LinkedObject.Document;source.Params.RiseFen=rise;source.recompute()
        for scale in [1,2]:doc.Layout.MmPerFen=scale;cases.append(check(doc,links))
    for name in ['UpperAng','Shoe']:
        source=links[name].LinkedObject.Document;source.Params.RiseFen=25;source.recompute()
    doc.Layout.MmPerFen=2;default=check(doc,links)
    shoe=links['Shoe'].LinkedObject.Document;shoe.Params.RiseFen=30;shoe.recompute()
    rejected=False
    try:check(doc,links)
    except AssertionError:rejected=True
    assert rejected, 'Unmatched source parameters must not pass'
    shoe.Params.RiseFen=25;shoe.recompute();check(doc,links)
    step=Part.read(str(OUT/f'{IDENT}.step'))
    assert step.isValid() and len(step.Solids)==5 and abs(step.Volume-default['volume_mm3'])<1e-4
    close_all()
    doc,links=open_node(OUT/f'{IDENT}-exploded.FCStd');assert doc.Layout.ExplodeFen==18
    before={k:l.Shape.BoundBox.Center for k,l in links.items()};doc.Layout.ExplodeFen=0
    check(doc,links)
    cfg=json.loads((ROOT/'data/assemblies'/f'{IDENT}.json').read_text())
    for item in cfg['instances']:
        delta=before[item['id']]-links[item['id']].Shape.BoundBox.Center
        assert abs(delta.z-18*2*item['layer'])<1e-6
        assert abs(delta.x)<1e-6 and abs(delta.y)<1e-6
    close_all()
    with tempfile.TemporaryDirectory(prefix='yingzao-upper-portable-') as directory:
        moved=Path(directory)
        for entry in json.loads((OUT/'bom.json').read_text()):
            rel=Path(entry['source']);target=moved/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
        target=moved/'assemblies'/IDENT/f'{IDENT}.FCStd';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(OUT/f'{IDENT}.FCStd',target)
        doc,links=open_node(target);portable=check(doc,links)
        assert all(Path(l.LinkedObject.Document.FileName).resolve().is_relative_to(moved.resolve()) for l in links.values())
        close_all()
    report=dict(native_assembly=True,reopened_cases=cases,bbox_mm_at_2_mm_per_fen=default['bbox_mm'],step_valid_solids=5,step_volume_matches_source=True,exploded_file_reopens_and_can_reassemble=True,relative_links_portable=True,mismatched_parameters_rejected=True,moved_copy_case=portable,printed=False,historical_fidelity='Named five-puzuo local node; 45 degree slope and machining are interpretations')
    (ROOT/'reports'/f'{IDENT}-independent-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('VERIFIED ASM-002: 4 source-parameter/scale cases, 4 area contacts, STEP, explosion, portable links',flush=True)


def validate_bundle(path):
    with tempfile.TemporaryDirectory(prefix='yingzao-node-zip-') as directory:
        root=Path(directory)
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in archive.namelist())
            archive.extractall(root)
        doc,links=open_node(root/'assemblies'/IDENT/f'{IDENT}.FCStd')
        check(doc,links)
        assert all(Path(l.LinkedObject.Document.FileName).resolve().is_relative_to(root.resolve()) for l in links.values())
        close_all()
    print('VERIFIED ASM-002 downloadable ZIP: five portable source dependencies',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--bundle');args=parser.parse_args()
    if args.bundle:validate_bundle(args.bundle)
    else:main()
