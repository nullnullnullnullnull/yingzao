"""Build, independently validate and optionally promote one approved fit repair."""
import argparse,copy,json,shutil,hashlib,tempfile
from collections import Counter
from pathlib import Path
from build_models import App,Part,ROOT
from fit06_workspace import TARGETS,STATES,prepare,registry,sha
from validate_complex import close_all,bounds_touch
import AssemblyApp

FOLDER=ROOT/'reports/issues/06-repair'
def configure(policy,reg,ident,include_hua=False):
 pending=[r for r in reg['contacts'] if r['status']=='pending_native_boolean_limit'];selected=pending+[r for r in reg['contacts'] if include_hua and ident=='ASM-008' and r.get('candidate_male',r['male'])=='HuaHead'];overrides=policy.setdefault('interface_overrides',{}).setdefault(ident,{})
 for r in selected:
  override=dict(method='rounded_patch',reason='原生面拉伸+边条+圆柱形成受控圆角偏移；最终毫米，零值旁路')
  if (ident=='ASM-006' and r['id']=='J0087') or (ident=='ASM-008' and r['id']=='J0095'):override.update(machining_part='Ang1',reason='原自动优先级选择会切断华头子；同一内部搭接界面改加工昂侧，保持原单侧总间隙及原始分配追溯')
  overrides[r['id']]=override
 policy['disabled_males'].setdefault(ident,{}).pop(TARGETS[ident],None)
 if include_hua:policy['disabled_males'].setdefault(ident,{}).pop('HuaHead',None)
 for r in pending:policy.setdefault('disabled_interfaces',{}).setdefault(ident,{}).pop(r['id'],None)
 policy.setdefault('regional_source_files',{})[ident]=reg['source_files']
 return [r['id'] for r in selected]

from regional_fit_checks import dense_points

def extra_checks(doc,objects,reg,old_shapes,ids,gap,scale):
 area=lambda s:0 if s.isNull() else s.Area
 def clip(surface,solid):
  if surface.isNull() or not surface.Faces:return Part.Shape()
  common=surface.common(solid)
  if common.isNull() or not common.Faces:return Part.Shape()
  return common.Faces[0] if len(common.Faces)==1 else Part.makeCompound(common.Faces)
 changed={r['male'] for r in reg['contacts'] if r['id'] in ids}
 nominal={i['id']:doc.getObject('Nominal_'+i['id']).Shape for i in reg['instances']};new={k:o.Shape for k,o in objects.items()};dense=[];bands=[]
 for r in reg['contacts']:
  if r['id'] not in ids:continue
  patch=nominal[r['a']].Faces[r['face_a']-1].common(nominal[r['b']].Faces[r['face_b']-1]);points=[p for f in patch.Faces for p in dense_points(f)];target=gap*r['clearance_fraction'];measured=[new[r['male']].distToShape(Part.Vertex(p))[0] for p in points]
  assert points and min(measured)>=target-1e-4,(r['id'],'dense clearance',gap,scale,min(measured),target)
  dense.append(dict(interface=r['id'],machining_part=r['male'],samples=len(points),minimum_mm=min(measured),requested_mm=target,worst_point_mm=list(points[measured.index(min(measured))])))
  # Independent localization bound: true patch rounded by target in-plane and
  # normal +/-target lies inside its bbox expanded by target. Never use actual
  # candidate cutters as the whitelist for their own material removal.
  if gap:
   b=patch.BoundBox;pad=target+1e-6;bands.append(Part.makeBox(b.XLength+2*pad,b.YLength+2*pad,b.ZLength+2*pad,App.Vector(b.XMin-pad,b.YMin-pad,b.ZMin-pad)))
 for k in set(new)-changed:
  assert new[k].cut(old_shapes[k]).Volume+old_shapes[k].cut(new[k]).Volume<1e-5,(k,'unrelated geometry changed',gap,scale)
 footprints=[]
 for r in reg['contacts']:
  if not r['status'].startswith('protected') or not changed.intersection([r['a'],r['b']]):continue
  patch=nominal[r['a']].Faces[r['face_a']-1].common(nominal[r['b']].Faces[r['face_b']-1]);before=clip(clip(patch,old_shapes[r['a']]),old_shapes[r['b']]);after=clip(clip(patch,new[r['a']]),new[r['b']]);lost=before.cut(after) if not before.isNull() and not after.isNull() else before.copy();unexplained=lost.copy();core=before.copy()
  for band in bands:
   if area(unexplained)>1e-5:unexplained=unexplained.cut(band)
   if area(core)>1e-5:core=core.cut(band)
  assert area(unexplained)<1e-5,(r['id'],'protected footprint loss outside compensation band',gap,scale,area(unexplained))
  assert area(before)<1e-5 or area(after)>1e-5,(r['id'],'entire protected contact lost',gap,scale)
  footprints.append(dict(interface=r['id'],kind=r['status'],before_mm2=area(before),after_mm2=area(after),lost_mm2=area(lost),protected_core_mm2=area(core),unexplained_loss_mm2=area(unexplained),full_footprint_identical=area(lost)<1e-5))
 # New algorithms can only remove material, hence cannot create interferences;
 # still directly verify every broad-phase pair in the three changed assemblies.
 collisions=[]
 from itertools import combinations
 for a,b in combinations(new,2):
  if bounds_touch(new[a].BoundBox,new[b].BoundBox) and new[a].common(new[b]).Volume>1e-5:collisions.append([a,b])
 assert not collisions,collisions
 return dict(dense_clearances=dense,protected_footprints=footprints,positive_volume_interferences=collisions)

def promote_candidate(base,ident,reg,input_registry_sha,output_files,include_hua=False):
 import build_production as build,register_production as register,validate_production as verify
 assert base.resolve().is_relative_to((ROOT/'tmp').resolve()),'Candidate must remain in an isolated workspace'
 for relative,digest in output_files.items():
  rel=Path(relative);assert not rel.is_absolute() and '..' not in rel.parts
  assert sha(base/'production'/ident/relative)==digest,'Validated output changed'
 assert not list((ROOT/f'production/{ident}/profiles').glob('*/profile.json')),'Re-export named profiles explicitly before promotion'
 register.ROOT=ROOT;register.OUT=ROOT/'data/production';build.ROOT=ROOT;verify.ROOT=ROOT
 assert sha(ROOT/f'data/production/interfaces/{ident}.json')==input_registry_sha,'Input registry changed during validation'
 live=json.loads((ROOT/'data/production/policy.json').read_text());configure(live,reg,ident,include_hua)
 managed=[ROOT/'data/production/policy.json',ROOT/f'data/production/interfaces/{ident}.json',ROOT/f'reports/production/{ident}.json']
 before_bytes={f:f.read_bytes() for f in managed}
 with tempfile.TemporaryDirectory(prefix='yingzao-fit06-promotion-') as td:
  backup=Path(td)/'production';shutil.copytree(ROOT/'production'/ident,backup)
  try:
   (ROOT/'data/production/policy.json').write_text(json.dumps(live,ensure_ascii=False,indent=2)+'\n');(ROOT/f'data/production/interfaces/{ident}.json').write_bytes((base/f'data/production/interfaces/{ident}.json').read_bytes())
   for relative,digest in output_files.items():
    f=base/'production'/ident/relative;assert sha(f)==digest;target=ROOT/'production'/ident/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,target)
   shutil.copyfile(base/f'reports/production/{ident}.json',ROOT/f'reports/production/{ident}.json')
   from production_context import context
   context(ident);register.assert_research_unchanged()
   assert all(sha(ROOT/'production'/ident/relative)==digest for relative,digest in output_files.items())
  except Exception:
   shutil.rmtree(ROOT/'production'/ident);shutil.copytree(backup,ROOT/'production'/ident)
   for f,payload in before_bytes.items():f.write_bytes(payload)
   raise

def run(ident,promote=False,include_hua=False):
 import build_production as build,register_production as register,validate_production as verify
 base=prepare(ROOT/'tmp/fit06-repair-work'/ident);shutil.copytree(ROOT/'data',base/'data',dirs_exist_ok=True);reg=registry(ident);input_registry_sha=sha(ROOT/f'data/production/interfaces/{ident}.json');policy=json.loads((base/'data/production/policy.json').read_text());target_ids=[r['id'] for r in reg['contacts'] if r['status']=='pending_native_boolean_limit'];ids=configure(policy,reg,ident,include_hua);assert ids,'No pending regions selected'
 (base/'data/production/policy.json').write_text(json.dumps(policy,ensure_ascii=False,indent=2)+'\n');register.OUT=base/'data/production';register.ROOT=base;trial=register.apply_policy(copy.deepcopy(reg));p=base/f'data/production/interfaces/{ident}.json';p.write_text(json.dumps(trial,ensure_ascii=False,indent=2)+'\n');build.ROOT=base;verify.ROOT=base
 build.build(ident)
 # Cache the old actual production geometry at the same settings, close every
 # old document before opening the private hierarchy (prevents external reuse).
 olddoc,oldobjs=verify.open_saved(ROOT/f'production/{ident}/{ident}-production.FCStd',reg);before={}
 intermediate=[(.15,1),(.19,.5),(.21,.5),(.29,1),(.3,.75),(.05,2)]
 states=STATES+intermediate+[(.2,.5),(0,2),(.3,1),(0,1)]
 for gap,scale in set(states):
  olddoc.PrintProfile.FitClearanceMm=gap;olddoc.PrintProfile.OutputScaleFactor=scale;olddoc.recompute();before[gap,scale]={k:o.Shape.copy() for k,o in oldobjs.items()}
 close_all();doc,objects=verify.open_saved(base/f'production/{ident}/{ident}-production.FCStd',trial);rows=[]
 for gap,scale in states:
  case=verify.inspect_case(doc,objects,trial,gap,scale);case.update(extra_checks(doc,objects,trial,before[gap,scale],ids,gap,scale));rows.append(case);(FOLDER/(ident+'-progress.json')).write_text(json.dumps(dict(assembly=ident,validated_states=rows,complete=False),ensure_ascii=False,indent=2)+'\n');print('REPAIR CHECK',ident,gap,scale,flush=True)
 # Serialize a non-default state and reopen it to reject cached-only success.
 doc.PrintProfile.FitClearanceMm=.3;doc.PrintProfile.OutputScaleFactor=.5;doc.recompute();saved=base/f'production/{ident}/roundtrip.FCStd';doc.saveAs(str(saved));source=App.openDocument(str(base/f'assemblies/{ident}/{ident}.FCStd'));build.rebind_nominal(doc,source,trial);doc.save();close_all();doc,objects=verify.open_saved(saved,trial);verify.inspect_case(doc,objects,trial,.3,.5);verify.inspect_case(doc,objects,trial,0,2);close_all()
 verify.validate(ident)
 report=dict(input_registry_sha256=input_registry_sha,assembly=ident,recovered_interfaces=target_ids,verified_interfaces=ids,supplemental_interfaces=[i for i in ids if i not in target_ids],expanded_existing_hua=include_hua,matrix_cases=rows,primary_matrix_states=12,extra_and_roundtrip_states=len(rows)-12,saved_roundtrip_verified=True,all_checks_passed=True,protected_core_preserved=True,full_footprint_preservation_claimed=False,printed=False,calibrated=False,nominal_research_changed=False,source_sha256=reg['source_files'],candidate_folder=(base/'production'/ident).relative_to(ROOT).as_posix(),promoted=False)
 output_files={f.relative_to(base/'production'/ident).as_posix():sha(f) for f in (base/'production'/ident).rglob('*') if f.is_file() and f.name!='roundtrip.FCStd' and f.suffix in ['.FCStd','.step','.stl','.json','.md','.png']}
 report['validated_output_sha256']=output_files
 if promote:
  promote_candidate(base,ident,reg,input_registry_sha,output_files,include_hua);report['promoted']=True
 progress=FOLDER/(ident+'-progress.json')
 if progress.exists():progress.unlink()
 (FOLDER/(ident+'-validation.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('REPAIR VERIFIED',ident,len(ids),'promoted',report['promoted'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--assembly',required=True,choices=list(TARGETS));p.add_argument('--include-hua',action='store_true');g=p.add_mutually_exclusive_group();g.add_argument('--promote',action='store_true');g.add_argument('--promote-validated',action='store_true');a=p.parse_args()
 if a.promote_validated:
  path=FOLDER/(a.assembly+'-validation.json');receipt=json.loads(path.read_text());assert receipt['all_checks_passed'] and not receipt['promoted'],'An unpromoted complete validation receipt is required'
  for relative,digest in receipt['source_sha256'].items():assert sha(ROOT/relative)==digest,'Research source changed'
  base=(ROOT/receipt['candidate_folder']).parents[1];promote_candidate(base,a.assembly,registry(a.assembly),receipt['input_registry_sha256'],receipt['validated_output_sha256'],receipt.get('expanded_existing_hua',False));receipt['promoted']=True;path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print('ADOPTED VERIFIED',a.assembly)
 else:run(a.assembly,a.promote,a.include_hua)
