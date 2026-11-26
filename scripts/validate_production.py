"""Independent verification of saved native production CAD, not builder geometry."""
import argparse,itertools,json,math,shutil,tempfile,zipfile
from pathlib import Path
from build_models import App,Part,ROOT
from register_production import assert_research_unchanged,dump,sha,interior
from validate_complex import close_all,bounds_touch
import AssemblyApp,MeshPart,Mesh

def verify_shape(s,name):
 assert not s.isNull() and s.isValid() and len(s.Solids)==1 and s.isClosed() and s.Volume>1e-5,name
 m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.04,AngularDeflection=.15,Relative=False)
 assert m.isSolid() and not m.hasNonManifolds(),(name,'non-manifold mesh')

def wall_candidates(s):
 """Positive material spans between overlapping opposed planes, not global LFS."""
 result=[];faces=[]
 for f in s.Faces:
  if type(f.Surface).__name__!='Plane':continue
  a,b,c,d=f.ParameterRange;faces.append((f,f.normalAt((a+b)/2,(c+d)/2),f.CenterOfMass))
 for (a,na,ca),(b,nb,cb) in itertools.combinations(faces,2):
  if na.dot(nb)>-.999999:continue
  depth=-(cb-ca).dot(na)
  if depth<1e-4 or (result and depth>=min(result)):continue
  moved=b.copy();moved.translate(na*depth)
  if not bounds_touch(a.BoundBox,moved.BoundBox):continue
  patch=a.common(moved)
  if patch.Area<1e-5 or not patch.Faces:continue
  p=interior(max(patch.Faces,key=lambda f:f.Area));mid=p-na*depth/2
  if s.isInside(mid,1e-6,False):result.append(depth)
 return min(result) if result else None

def open_saved(path,reg):
 d=App.openDocument(str(path));d.recompute();assert d.Assembly.TypeId=='Assembly::AssemblyObject'
 return d,{i['id']:d.getObject(i['id']) for i in reg['instances']}

def inspect_case(d,objects,reg,gap,factor):
 from parameter_rules import production_parameters
 production_parameters(gap,factor)
 p=d.PrintProfile;p.OutputScaleFactor=factor;p.FitClearanceMm=gap;p.ExplodeStepMm=0;d.recompute()
 errors=[(o.Name,o.State) for o in d.Objects if 'Error' in o.State or 'Invalid' in o.State];assert not errors,errors
 shapes={k:o.Shape for k,o in objects.items()};nominal={k:d.getObject('Nominal_'+k).Shape for k in shapes};measured=[];extra=[]
 for k,s in shapes.items():
  verify_shape(s,k)
  tol=max(1e-5,nominal[k].Volume*1e-9)
  assert s.cut(nominal[k]).Volume<tol,(k,'material outside source')
  if gap==0:assert nominal[k].cut(s).Volume<tol,(k,'zero gap fails to restore source')
  # Side-only processing preserves global vertical bearing/stop datum heights.
  for name in ['ZMin','ZMax']:assert abs(getattr(s.optimalBoundingBox(False),name)-getattr(nominal[k].optimalBoundingBox(False),name))<1e-5,(k,'bearing elevation changed',name)
 for r in reg['contacts']:
  if not r['male']:continue
  sample=App.Vector(*r['sample'])*factor;actual=shapes[r['male']].distToShape(Part.Vertex(sample))[0];target=gap*r['clearance_fraction']
  assert actual>=target-1e-4,(r['id'],'insufficient gap',actual,target)
  if actual>target+1e-4:extra.append(dict(interface=r['id'],requested_wall_mm=target,measured_nearest_mm=actual,reason='intersecting local reliefs; minimum clearance met'))
  measured.append(actual)
 return dict(FitClearanceMm=gap,OutputScaleFactor=factor,all_single_closed_manifold=True,subset_of_nominal=True,zero_geometry_restored=gap==0,bearing_elevations_preserved=True,minimum_measured_wall_clearance_mm=min(measured) if measured else None,additional_relief_regions=extra,instance_count=len(shapes))

def insertion_checks(d,reg,objects):
 """Pairwise sampled straight translations; NOT global assembly proof."""
 groups={}
 for r in reg['contacts']:
  if r['male']:groups.setdefault((r['male'],r['female']),r)
 result=[]
 for (a,b),r in groups.items():
  male=objects[a].Shape;female=objects[b].Shape;bb=Part.makeCompound([male,female]).BoundBox
  dirs=[App.Vector(0,0,1)]
  axis=r['insertion_axis']
  if axis in ['X','Y']:
   v=App.Vector(1,0,0) if axis=='X' else App.Vector(0,1,0);dirs.extend([v,-v])
  passed=None
  for direction in dirs:
   length=max(bb.XLength,bb.YLength,bb.ZLength)+2;okay=True
   for step in range(1,13):
    trial=male.copy();trial.translate(direction*(length*step/12))
    if bounds_touch(trial.BoundBox,female.BoundBox) and trial.common(female).Volume>1e-5:okay=False;break
   if okay:passed=[direction.x,direction.y,direction.z];break
  result.append(dict(male=a,female=b,status='sampled_pair_path_clear' if passed else 'pending_no_straight_pair_path_found',withdrawal_direction=passed,samples=12,continuous_path_proven=False,global_assembly_order_proven=False))
 return result

def validate(ident):
 assert_research_unchanged();folder=ROOT/'production'/ident;reg=json.loads((folder/'interfaces.json').read_text());d,objects=open_saved(folder/f'{ident}-production.FCStd',reg)
 assert d.PrintProfile.FitClearanceMm==0
 cases=[]
 for gap,factor in [(0,1),(.1,1),(.2,1),(.3,1),(.2,.5),(.2,2)]:
  cases.append(inspect_case(d,objects,reg,gap,factor));print('CHECK',ident,gap,factor,flush=True)
 d.PrintProfile.OutputScaleFactor=1;d.PrintProfile.FitClearanceMm=.2;d.recompute();shapes={k:o.Shape.copy() for k,o in objects.items()}
 collisions=[]
 for a,b in itertools.combinations(shapes,2):
  if bounds_touch(shapes[a].BoundBox,shapes[b].BoundBox) and shapes[a].common(shapes[b]).Volume>1e-5:collisions.append([a,b])
 assert not collisions,collisions
 paths=insertion_checks(d,reg,objects)
 walls={k:wall_candidates(s) for k,s in shapes.items()};snapshot={k:(s.Volume,s.optimalBoundingBox(False).Center) for k,s in shapes.items()}
 d.PrintProfile.ExplodeStepMm=20;d.recompute()
 for i in reg['instances']:
  s=objects[i['id']].Shape;vol,centre=snapshot[i['id']];assert abs(vol-s.Volume)<1e-4;delta=s.optimalBoundingBox(False).Center-centre;assert abs(delta.z-i['layer']*20)<1e-4
 close_all();d,objects=open_saved(folder/f'{ident}-gap020.FCStd',reg);assert abs(d.PrintProfile.FitClearanceMm-.2)<1e-8
 step=Part.read(str(folder/'gap020'/f'{ident}.step'));compound=Part.makeCompound([o.Shape for o in objects.values()]);assert step.isValid() and len(step.Solids)==len(objects) and abs(step.Volume-compound.Volume)<.02
 for k,o in objects.items():
  m=Mesh.Mesh(str(folder/'gap020/parts'/f'{k}.stl'));assert m.isSolid() and not m.hasNonManifolds(),k
  for ax in 'XYZ':assert abs(getattr(m.BoundBox,ax+'Length')-getattr(o.Shape.optimalBoundingBox(False),ax+'Length'))<.002,(k,ax)
 close_all()
 manifest=json.loads((folder/'manifest.json').read_text());report=dict(assembly=ident,cases=cases,default_saved_gap_mm=0,exported_trial_gap_mm=.2,positive_volume_interferences=collisions,all_instance_stls_manifold=True,step_solids=len(objects),step_volume_matches=True,explosion_preserves_compensation=True,pairwise_insertion_checks=paths,pending_pair_paths=sum(p['status'].startswith('pending') for p in paths),parallel_planar_material_span_mm=walls,wall_assessment='Legacy opposed-planar material samples, not global minimum. Supplementary inward-normal FDM screening is in reports/issues/08.json; slicing and curved/pointed features still need review.',continuous_path_report='reports/issues/07.json',feature_screening_report='reports/issues/08.json',original_files_unchanged=assert_research_unchanged(),source_files=manifest['source_files'],native_production_file=True,printed=False,calibrated=False)
 dump(ROOT/'reports/production'/f'{ident}.json',report);print('VERIFIED',ident,'pending pair paths',report['pending_pair_paths'],flush=True)

def verify_bundle(path):
 ident=Path(path).name.split('-production')[0];reg=json.loads((ROOT/'data/production/interfaces'/f'{ident}.json').read_text())
 with tempfile.TemporaryDirectory(prefix='yingzao-print-package-') as td:
  base=Path(td)
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
  for suffix,gap in [('production',0),('gap020',.2)]:
   d,objects=open_saved(base/'production'/ident/f'{ident}-{suffix}.FCStd',reg);assert abs(d.PrintProfile.FitClearanceMm-gap)<1e-8
   assert all(valid_obj(o.Shape) for o in objects.values())
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values()), 'external dependency escapes extracted package'
   for k in objects:
    f=Path(d.getObject('Nominal_'+k).LinkedObject.Document.FileName).resolve();assert f.is_relative_to(base.resolve()),f
   close_all()
  for profile in (base/'production'/ident/'profiles').glob('*/profile.json'):
   info=json.loads(profile.read_text());cad=next(profile.parent.glob('*.FCStd'));d,objects=open_saved(cad,reg)
   assert abs(d.PrintProfile.FitClearanceMm-info['FitClearanceMm'])<1e-8
   assert all(valid_obj(o.Shape) for o in objects.values())
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values()), 'external dependency escapes extracted package'
   for k in objects:
    f=Path(d.getObject('Nominal_'+k).LinkedObject.Document.FileName).resolve();assert f.is_relative_to(base.resolve()),f
   close_all()
 print('VERIFIED PRODUCTION BUNDLE',ident,flush=True)
def verify_calibration_bundle(path):
 with tempfile.TemporaryDirectory(prefix='yingzao-calibration-package-') as td:
  base=Path(td)
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
  files=list(base.rglob('*.FCStd'));assert len(files)==16
  for cad in files:
   d=App.openDocument(str(cad));d.recompute()
   assert not [(o.Name,o.State) for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
   assert valid_obj(d.Male.Shape) and valid_obj(d.Female.Shape)
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values())
   close_all()
 print('VERIFIED CALIBRATION BUNDLE',len(files),flush=True)
def valid_obj(s):return s.isValid() and s.isClosed() and len(s.Solids)==1 and s.Volume>0
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='*');p.add_argument('--bundle');p.add_argument('--calibration-bundle');a=p.parse_args()
 if a.bundle:verify_bundle(a.bundle)
 elif a.calibration_bundle:verify_calibration_bundle(a.calibration_bundle)
 else:
  for i in a.only or [f'ASM-{i:03}' for i in range(1,10)]:validate(i)
