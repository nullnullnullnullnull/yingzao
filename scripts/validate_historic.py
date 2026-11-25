"""Independent saved-file checks for the four historical FreeCAD studies.

Reports measured geometry, unresolved contacts, and source coverage separately.
Never turns a successful CAD test into a historical-fidelity certification.
"""
import argparse
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import zipfile
from build_models import App,Part,ROOT
from validate_complex import face_cache,contact_area,bounds_touch,close_all
import AssemblyApp
import Mesh

def open_doc(path,cfg):
 d=App.openDocument(str(path));d.recompute();assert d.Assembly.TypeId=='Assembly::AssemblyObject'
 links={i['id']:d.getObject(i['id']) for i in cfg['instances']}
 assert all(o.TypeId=='App::Link' and o.LinkedObject for o in links.values())
 return d,links

def audit(doc,links,cfg,base):
 doc.recompute();assert not [(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
 shapes={k:o.Shape for k,o in links.items()};fc={k:face_cache(s) for k,s in shapes.items()};collisions=[];contacts=[]
 for k,s in shapes.items():assert s.isValid() and len(s.Solids)==1 and s.Solids[0].isClosed() and s.Volume>1e-6,k
 for a,b in itertools.combinations(shapes,2):
  if not bounds_touch(shapes[a].BoundBox,shapes[b].BoundBox):continue
  v=shapes[a].common(shapes[b]).Volume
  if v>1e-5:collisions.append(dict(a=a,b=b,volume_mm3=v))
  area=contact_area(fc[a],fc[b])
  if area>1e-5:contacts.append(dict(a=a,b=b,area_mm2=area))
 assert not collisions,collisions
 reached={'LuDou'}
 while True:
  new=reached|{p['b'] for p in contacts if p['a'] in reached}|{p['a'] for p in contacts if p['b'] in reached}
  if new==reached:break
  reached=new
 for k in shapes:
  source=Path(doc.getObject('Raw_'+k).LinkedObject.Document.FileName).resolve();assert source.is_relative_to(base.resolve()),source
 compound=Part.makeCompound(list(shapes.values()));b=compound.optimalBoundingBox(False)
 return dict(output_scale=doc.Layout.OutputScale,instance_count=len(shapes),positive_volume_interferences=collisions,positive_area_contacts=contacts,all_connected_to_base=reached==set(shapes),disconnected_instances=sorted(set(shapes)-reached),bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=compound.Volume,retained_stock_fractions={k:s.Volume/doc.getObject('Raw_'+k).Shape.Volume for k,s in shapes.items()})

def validate(ident):
 cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());folder=ROOT/'assemblies'/ident
 doc,links=open_doc(folder/f'{ident}.FCStd',cfg);assert doc.Layout.ExplodeFen==0;cases=[]
 for scale in [.05,.1]:
  doc.Layout.OutputScale=scale;cases.append(audit(doc,links,cfg,ROOT));print(ident,'AUDIT',scale,'disconnected',cases[-1]['disconnected_instances'],flush=True)
 for a,b in zip(cases[1]['bbox_mm'],cases[0]['bbox_mm']):assert abs(a-2*b)<1e-4
 assert abs(cases[1]['volume_mm3']-8*cases[0]['volume_mm3'])<.02
 doc.Layout.OutputScale=.05;doc.recompute();default={k:(o.Shape.Volume,o.Shape.optimalBoundingBox(False).Center) for k,o in links.items()}
 step=Part.read(str(folder/f'{ident}.step'));compound=Part.makeCompound([o.Shape for o in links.values()]);assert step.isValid() and len(step.Solids)==len(links) and abs(step.Volume-compound.Volume)<.02
 for k,o in links.items():
  mesh=Mesh.Mesh(str(folder/'parts'/f'{k}.stl'));assert mesh.isSolid(),k
  for ax in 'XYZ':assert abs(getattr(mesh.BoundBox,ax+'Length')-getattr(o.Shape.optimalBoundingBox(False),ax+'Length'))<.002,(k,ax)
 close_all();doc,links=open_doc(folder/f'{ident}-exploded.FCStd',cfg)
 assert doc.Layout.ExplodeFen==cfg['exploded_step_fen']
 for i in cfg['instances']:
  s=links[i['id']].Shape;v,centre=default[i['id']];assert abs(s.Volume-v)<1e-4
  delta=s.optimalBoundingBox(False).Center-centre;assert abs(delta.z-i['layer']*cfg['exploded_step_fen']*.05)<1e-5
 doc.Layout.ExplodeFen=0;back=audit(doc,links,cfg,ROOT);close_all()
 with tempfile.TemporaryDirectory(prefix='yingzao-historic-') as td:
  moved=Path(td)
  from shared_templates import dependency_closure
  sources=[ROOT/b['source'] for b in json.loads((folder/'bom.json').read_text())]
  for source in dependency_closure(sources):
   target=moved/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
  dest=moved/'assemblies'/ident/f'{ident}.FCStd';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(folder/f'{ident}.FCStd',dest)
  doc,links=open_doc(dest,cfg);portable=audit(doc,links,cfg,moved);close_all()
 # Contacts are a required structural-display condition, independent of evidence.
 assert all(c['all_connected_to_base'] for c in cases),[c['disconnected_instances'] for c in cases]
 report=dict(native_assembly=True,source_inventory_matches=False,inventory_status='model BOM only; no historical inventory certification',reopened_cases=cases,bbox_mm_at_default_scale=cases[0]['bbox_mm'],step_valid_solids=len(cfg['instances']),step_volume_matches_source=True,all_instance_stls_closed=True,relative_links_portable=True,explosion_preserves_machined_geometry=True,exploded_file_reopens_and_can_reassemble=True,moved_copy_case=portable,printed=False,historical_fidelity='Unverified research reconstruction; mixed A/B/C/D evidence; unknown axis and concealed joinery')
 (ROOT/'reports'/f'{ident}-independent-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('VERIFIED',ident,len(cfg['instances']),flush=True)

def bundle(path):
 ident=Path(path).name.split('-FreeCAD')[0];cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text())
 with tempfile.TemporaryDirectory(prefix='yingzao-historic-zip-') as td:
  moved=Path(td)
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(moved)
  doc,links=open_doc(moved/'assemblies'/ident/f'{ident}.FCStd',cfg);r=audit(doc,links,cfg,moved);assert r['all_connected_to_base'];close_all()
 print('VERIFIED BUNDLE',ident,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='*');p.add_argument('--bundle');a=p.parse_args()
 if a.bundle:bundle(a.bundle)
 else:
  for i in a.only or ['ASM-006','ASM-007','ASM-008','ASM-009']:validate(i)
