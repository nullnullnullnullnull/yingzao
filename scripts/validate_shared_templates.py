"""Independent saved-CAD checks for the approved shared-template migration."""
import argparse,json,hashlib,tempfile,shutil
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import CASE_IDS,VARIANTS,FAMILIES,result,template_path,dependency_closure
from validate_complex import close_all
import AssemblyApp,Mesh
BASE=ROOT/'tmp/shared-merge-before'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def valid(doc,shape):
 assert not [(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
 assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1 and shape.Volume>0

def models():
 reports=[]
 for ident,family in VARIANTS.items():
  path=ROOT/'models'/ident/(ident+'.FCStd');old=App.openDocument(str(BASE/(ident+'.FCStd')));original=result(old)
  d=App.openDocument(str(path));d.recompute();final=result(d);valid(d,final.Shape)
  assert final.TypeId=='App::Link' and final.LinkCopyOnChange=='Tracking' and final.LinkCopyOnChangeSource
  src=Path(final.LinkCopyOnChangeSource.Document.FileName).resolve();assert src==template_path(family).resolve(),(ident,src)
  step=Part.read(str(ROOT/'exports'/ident/(ident+'.step')));assert step.isValid() and abs(step.Volume-final.Shape.Volume)<.001
  mesh=Mesh.Mesh(str(ROOT/'exports'/ident/(ident+'.stl')));assert mesh.isSolid() and not mesh.hasNonManifolds()
  for axis in 'XYZ':assert abs(getattr(mesh.BoundBox,axis+'Length')-getattr(final.Shape.optimalBoundingBox(False),axis+'Length'))<.002
  key='OutputScale' if ident in CASE_IDS else 'MmPerFen';initial=getattr(d.Params,key);cases=[]
  for scale in ([.05,.1] if ident in CASE_IDS else [1,2]):
   setattr(old.Params,key,scale);old.recompute();setattr(d.Params,key,scale);d.recompute();valid(d,final.Shape)
   delta=original.Shape.cut(final.Shape).Volume+final.Shape.cut(original.Shape).Volume;assert delta<1e-5,(ident,scale,delta)
   cases.append(dict(scale=scale,symmetric_volume_difference_mm3=delta))
  setattr(d.Params,key,initial);d.recompute();before=final.Shape.Volume;field='Length' if ident in CASE_IDS else 'LengthFen';v=getattr(d.Params,field);setattr(d.Params,field,v+4);d.recompute();valid(d,final.Shape);assert abs(final.Shape.Volume-before)>1e-5,(ident,'dimension not driven')
  close_all()
  with tempfile.TemporaryDirectory(prefix='yingzao-shared-source-') as td:
   base=Path(td)
   for source in dependency_closure([path]):
    target=base/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
   d=App.openDocument(str(base/path.relative_to(ROOT)));d.recompute();valid(d,result(d).Shape)
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values())
   close_all()
  reports.append(dict(id=ident,family=family,equivalent_cases=cases,independent_parameter_edit=True,relative_dependencies_portable=True,native_tracking_link=True,step_volume_matches=True,stl_closed_manifold=True))
  print('CHECKED SPEC',ident,flush=True)
 # Editing one building specification cannot affect another or its common source.
 d1=App.openDocument(str(ROOT/'models/ZG-FANG/ZG-FANG.FCStd'));d2=App.openDocument(str(ROOT/'models/FG-FANG/FG-FANG.FCStd'));v=result(d2).Shape.Volume;d1.Params.Length+=20;d1.recompute();d2.recompute();assert abs(result(d2).Shape.Volume-v)<1e-6;close_all()
 return reports

def assemblies(save=False):
 results=[]
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];path=ROOT/'assemblies'/ident/(ident+'.FCStd');d=App.openDocument(str(path));d.recompute();differences=[]
  for item in cfg['instances']:
   current=d.getObject(item['id']).Shape;valid(d,current);old=Part.Shape();old.read(str(BASE/ident/(item['id']+'.brep')));delta=old.cut(current).Volume+current.cut(old).Volume
   assert delta<1e-5,(ident,item['id'],delta);differences.append(delta)
  if save and any(i['part'] in VARIANTS for i in cfg['instances']):
   d.save();close_all();d=App.openDocument(str(path.with_name(ident+'-exploded.FCStd')));d.recompute();d.save()
  close_all()
  bompath=path.parent/'bom.json';bom=json.loads(bompath.read_text())
  if save:
   for row in bom:
    row['sha256']=sha(ROOT/row['source'])
    if row['part'] in CASE_IDS:row['class']='standard';row['shared_template']=CASE_IDS[row['part']]
   bompath.write_text(json.dumps(bom,ensure_ascii=False,indent=2)+'\n')
  results.append(dict(id=ident,instances=len(differences),max_symmetric_volume_difference_mm3=max(differences),all_valid_closed_solids=True))
  print('CHECKED ASSEMBLY',ident,len(differences),flush=True)
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--save-assemblies',action='store_true');a=p.parse_args();specs=models();assemblies_result=assemblies(a.save_assemblies)
 before=json.loads((BASE/'source-hashes.json').read_text());unchanged=[]
 for relative,h in before.items():
  if Path(relative).parent.name in VARIANTS:continue
  assert sha(ROOT/relative)==h,relative;unchanged.append(relative)
 report=dict(approved_case_variants=12,public_defaults=2,canonical_templates=2,specifications=specs,assemblies=assemblies_result,instance_count=sum(r['instances'] for r in assemblies_result),unchanged_other_model_sources=len(unchanged),historical_evidence_changed=False,printed=False)
 (ROOT/'reports/shared-templates-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('SHARED VALIDATION COMPLETE',flush=True)
