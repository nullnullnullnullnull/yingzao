"""Snapshot, migrate and independently verify the approved second sharing round."""
import argparse,json,hashlib,shutil,subprocess,tempfile
from pathlib import Path
from build_models import App,Part,ROOT,render
from shared_templates import result,dependency_closure
from validate_complex import close_all
import AssemblyApp
BASE=ROOT/'tmp/shared-round-two-baseline'
STAGES={'dou':['DL-ROOT','DL-SMALL','BG-SMALL','BG-ROOT'],
'gong':[f'{c}-{k}' for c in ['ZG','DL','BG','FG'] for k in ['HUA1','HUA2','MUD','SLOW','LING']]+[f'{c}-HUAHEAD' for c in ['ZG','BG','FG']],
'ang':[f'{c}-ANG{i}' for c in ['ZG','BG','FG'] for i in [1,2]]}
OLD_DOU=['ZG-ROOT','ZG-SMALL','FG-ROOT','FG-SMALL','DOU-004']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def snapshot():
 assert not BASE.exists(),'Baseline already exists; do not overwrite'
 paths=list((ROOT/'models').glob('*/*.FCStd'))+list((ROOT/'assemblies').glob('ASM-*/*.FCStd'))
 for source in dependency_closure(paths):
  target=BASE/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
 for file in ['historic-components.json','components.json','complex-components.json']:
  target=BASE/'data'/file;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'data'/file,target)
 dump(BASE/'hashes.json',{p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'models').rglob('*.FCStd') if not p.name.startswith('.')})
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];d=App.openDocument(str(ROOT/'assemblies'/ident/(ident+'.FCStd')));d.recompute()
  for item in cfg['instances']:
   target=BASE/'brep'/ident/(item['id']+'.brep');target.parent.mkdir(parents=True,exist_ok=True);d.getObject(item['id']).Shape.exportBrep(str(target))
  close_all()
 report=dict(baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),target_counts={k:len(v) for k,v in STAGES.items()},target_count=33,saved_models=95,assembly_instances=349,cad_dependency_files=len(dependency_closure(paths)),source_hashes= json.loads((BASE/'hashes.json').read_text()),printed=False)
 dump(ROOT/'reports/shared-round-two-baseline.json',report);print('BASELINE COMPLETE',flush=True)

def specs():
 records=[]
 for file in ['historic-components.json','components.json','complex-components.json']:records+=json.loads((ROOT/'data'/file).read_text())
 return {s['id']:s for s in records}
def verify_spec(ident):
 from shared_templates import template_path,FAMILIES
 import Mesh
 old=App.openDocument(str(BASE/'models'/ident/(ident+'.FCStd')));baseline=result(old)
 d=App.openDocument(str(ROOT/'models'/ident/(ident+'.FCStd')));d.recompute();current=result(d)
 assert current.TypeId=='App::Link' and current.LinkCopyOnChange=='Tracking'
 key='OutputScale' if ident!='DOU-004' else 'MmPerFen';initial=getattr(d.Params,key);cases=[]
 for scale in ([.05,.1] if ident!='DOU-004' else [1,2]):
  setattr(old.Params,key,scale);old.recompute();setattr(d.Params,key,scale);d.recompute();s=current.Shape
  assert s.isValid() and s.isClosed() and len(s.Solids)==1
  assert not [(o.Name,o.State) for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]
  delta=s.cut(baseline.Shape).Volume+baseline.Shape.cut(s).Volume;assert delta<1e-5,(ident,scale,delta)
  for prop in ['XMin','XMax','YMin','YMax','ZMin','ZMax']:assert abs(getattr(s.optimalBoundingBox(False),prop)-getattr(baseline.Shape.optimalBoundingBox(False),prop))<1e-5
  cases.append(dict(scale=scale,symmetric_volume_difference_mm3=delta))
 setattr(d.Params,key,initial);d.recompute();before=current.Shape.Volume
 field='Rear' if 'ANG' in ident else 'Front' if ident.endswith('HUAHEAD') else 'LengthFen' if ident=='DOU-004' else 'Length'
 value=getattr(d.Params,field);setattr(d.Params,field,value+4);d.recompute();assert current.Shape.isValid() and len(current.Shape.Solids)==1 and abs(current.Shape.Volume-before)>1e-5,(ident,'edit failed')
 setattr(d.Params,field,value);d.recompute()
 targeted=[]
 if ident in ['DL-ROOT','DL-SMALL','BG-SMALL']:
  width=d.Params.BottomWidth;d.Params.BottomWidth=width-2;d.recompute();assert current.Shape.isValid() and abs(current.Shape.Volume-before)>1e-5;assert d.Params.BottomLength==specs()[ident]['parameters']['BottomLength']['value'];targeted.append('independent_bottom_width')
 elif ident=='BG-ROOT':
  ratio=d.Params.LobeInsetRatio;d.Params.LobeInsetRatio=ratio*.9;d.recompute();assert current.Shape.isValid() and abs(current.Shape.Volume-before)>1e-5;targeted.append('lobed_inset_ratio_D_only')
 elif 'ANG' in ident:
  d.Params.Slope*=1.05;d.recompute();assert current.Shape.isValid() and len(current.Shape.Solids)==1;targeted.append('slope_5percent')
 elif ident.endswith(('HUA1','HUA2')):
  d.Params.TipHeight-=2;d.recompute();assert current.Shape.isValid();targeted.append('raised_tip_height')
 close_all()
 d=App.openDocument(str(ROOT/'models'/ident/(ident+'.FCStd')));d.recompute();s=result(d).Shape;step=Part.read(str(ROOT/'exports'/ident/(ident+'.step')));assert abs(step.Volume-s.Volume)<.001
 mesh=Mesh.Mesh(str(ROOT/'exports'/ident/(ident+'.stl')));assert mesh.isSolid() and not mesh.hasNonManifolds();close_all()
 with tempfile.TemporaryDirectory(prefix='yingzao-r2-spec-') as td:
  base=Path(td);path=ROOT/'models'/ident/(ident+'.FCStd')
  for source in dependency_closure([path]):
   target=base/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
  d=App.openDocument(str(base/path.relative_to(ROOT)));d.recompute();s=result(d).Shape;assert s.isValid() and s.isClosed()
  assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values());close_all()
 print('VERIFIED SPEC',ident,flush=True)
 return dict(id=ident,cases=cases,independent_edit=True,targeted_checks=targeted,step_matches=True,stl_manifold=True,portable=True)

def migrate(stage):
 from workflow_metadata import reject_completed_migration
 reject_completed_migration(ROOT,STAGES[stage],2)
 from shared_templates import CASE_IDS,FAMILIES,rebuild_variant,build_families,template_path
 ids=STAGES[stage]+(OLD_DOU if stage=='dou' else [])
 families=set(CASE_IDS.get(i,'STD-DOU-CROSS') for i in ids);build_families(families)
 for ident in ids:
  rebuild_variant(ident);print('BUILT SPEC',ident,flush=True)
 rows=[verify_spec(i) for i in ids]
 # Confirm that editing one variant cannot change a peer in the same family.
 first=ids[0];peer=next(i for i in ids[1:] if CASE_IDS.get(i)==CASE_IDS.get(first))
 a=App.openDocument(str(ROOT/'models'/first/(first+'.FCStd')));b=App.openDocument(str(ROOT/'models'/peer/(peer+'.FCStd')));v=result(b).Shape.Volume
 field='Rear' if stage=='ang' else 'Length';setattr(a.Params,field,getattr(a.Params,field)+5);a.recompute();b.recompute();assert abs(result(b).Shape.Volume-v)<1e-6;close_all()
 for file in ['historic-components.json','components.json','complex-components.json']:
  path=ROOT/'data'/file;records=json.loads(path.read_text())
  for spec in records:
   ident=spec['id']
   if ident not in ids:continue
   family=CASE_IDS.get(ident,'STD-DOU-CROSS');spec['shared_template']=dict(id=family,source=template_path(family).relative_to(ROOT).as_posix(),default_spec=FAMILIES[family]['prototype'],role='通用默认规格' if ident=='DOU-004' else '建筑尺寸规格');spec['version']='0.3.0'
   if ident!='DOU-004':spec['asset_class']='标准构件';spec['geometry_scope']='共享研究形制的建筑尺寸规格；原证据等级保留，未加工'
   if ident=='BG-ROOT':
    spec['shared_template']['evidence_scope']='单案例D级轮廓近似；8瓣/64采样为当前拓扑版本'
    spec['shape_controls']={'LobeInsetRatio':dict(value=.07,label='瓣形凹入比例',unit='比例',description='D · 当前研究近似，不是实测尺寸；当前8瓣/64采样拓扑')}
   card=ROOT/'models'/ident/'README.md';text=card.read_text().replace('专用参数研究模板，未加工、未实物验证。','共享研究形制的建筑尺寸规格，未加工、未实物验证。').replace('版本0.1.0','版本0.3.0').replace('模型版本：0.2.0','模型版本：0.3.0');text+='\n## 第二轮共享参数形制\n\n版本0.3.0，标准构件的独立建筑规格（DOU-004为通用默认规格）。共享源：'+family+'。使用FreeCAD原生Tracking链接；Params编辑尺寸，OutputScale独立控制输出。原参数值、来源和研究假设不变；此分类不代表历史形制已核验。源件必须连同models/templates依赖交付。\n'
   if stage=='dou':text+='\n新版矩形斗支持独立底面长宽；旧等收分建筑规格默认值不变，DOU-004的InsetFen仍适配为两方向相同收分。瓜瓣轮廓8瓣/64采样仅是当前D级研究拓扑，LobeInsetRatio默认0.07；改变瓣数须建立新形制并重新检查。\n'
   if stage=='gong':text+='\n中央加高、平顶、非对称前段是独立形制。平顶的TipHeight随Height，非对称前段Length由Rear+Front驱动；Rear保留原有有符号坐标含义。\n'
   card.write_text(text)
  dump(path,records)
 records=specs();active={i:s['shared_template'] for i,s in records.items() if s.get('shared_template')}
 dump(ROOT/'data/shared-templates.json',dict(version=2,case_variants=[i for i in active if i not in ['DOU-004','CHEN-101']],variants={i:dict(family=s['id'],source=s['source']) for i,s in active.items()},canonical_geometry_unit='mm',historical_evidence_retained=True))
 for family in families:
  path=template_path(family);d=App.openDocument(str(path));root=next(o for o in d.Objects if 'FamilyID' in o.PropertiesList);fields={name:dict(default=float(getattr(root,name)),unit='ratio' if name in ['SlopeRatio','LobeInsetRatio'] else 'mm') for name in FAMILIES[family]['fields']};close_all()
  (path.parent/'README.md').write_text('# '+family+'\n\n共享原生FreeCAD研究形制，v0.3.0。Configuration长度为物理毫米，OutputScale独立；Tracking规格以各自Params驱动。只承诺reports/shared-round-two-'+stage+'.json中的规格、两种缩尺和扰动点，不保证任意参数组合。瓣数/采样拓扑不开放任意修改；轮廓假设保留原D级证据。\n\n'+ '\n'.join(f'- {name}: {meta["default"]} {meta["unit"]}' for name,meta in fields.items())+'\n\n几何源更新后须重建规格、装配及生产接口，完整依赖必须一起交付。\n')
  dump(path.parent/'parameters.json',dict(fields=fields,output_scale=dict(default=1,unit='ratio'),supported_specs=[i for i,s in active.items() if s['id']==family],validated_scale_cases='historic .05/.1; DOU-004 1/2mm per fen',arbitrary_combinations_verified=False))
 baseline=json.loads((BASE/'data/historic-components.json').read_text());current=json.loads((ROOT/'data/historic-components.json').read_text())
 assert all(a['parameters']==b['parameters'] and a['source_references']==b['source_references'] and a['assumptions']==b['assumptions'] for a,b in zip(baseline,current))
 dump(ROOT/'reports'/('shared-round-two-'+stage+'.json'),dict(stage=stage,new_case_specs=STAGES[stage],old_specs_regressed=OLD_DOU if stage=='dou' else [],checks=rows,specifications_isolated=True,historical_values_and_evidence_unchanged=True,printed=False))
 print('STAGE PASSED',stage,flush=True)

def verify_assemblies(stage,save=True):
 active=specs();rows=[]
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];path=ROOT/'assemblies'/ident/(ident+'.FCStd');d=App.openDocument(str(path));d.recompute();maxdelta=0
  for item in cfg['instances']:
   current=d.getObject(item['id']).Shape;old=Part.Shape();old.read(str(BASE/'brep'/ident/(item['id']+'.brep')))
   assert current.isValid() and len(current.Solids)==1 and current.isClosed(),(ident,item['id'])
   delta=old.cut(current).Volume+current.cut(old).Volume;assert delta<1e-5,(ident,item['id'],delta);maxdelta=max(maxdelta,delta)
  if save:d.save()
  close_all()
  if save:
   expanded=path.with_name(ident+'-exploded.FCStd');d=App.openDocument(str(expanded));d.recompute();d.save();close_all()
   bompath=path.parent/'bom.json';bom=json.loads(bompath.read_text())
   for row in bom:
    row['sha256']=sha(ROOT/row['source'])
    if active.get(row['part'],{}).get('shared_template'):row['class']='standard';row['shared_template']=active[row['part']]['shared_template']['id']
   dump(bompath,bom)
  rows.append(dict(id=ident,instances=len(cfg['instances']),max_symmetric_volume_difference_mm3=maxdelta));print('ASSEMBLY EQUIVALENT',stage,ident,flush=True)
 dump(ROOT/'reports'/('shared-round-two-'+stage+'-assemblies.json'),dict(stage=stage,instances=349,assemblies=rows,printed=False))

def refresh_lock():
 path=ROOT/'data/production/research-lock.json';lock=json.loads(path.read_text())
 for name in list(lock):lock[name]=sha(ROOT/name)
 for file in (ROOT/'models/templates').glob('*/*.FCStd'):lock[file.relative_to(ROOT).as_posix()]=sha(file)
 dump(path,lock)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--snapshot',action='store_true');p.add_argument('--stage',choices=list(STAGES));a=p.parse_args()
 if a.snapshot:snapshot()
 if a.stage:migrate(a.stage);verify_assemblies(a.stage);refresh_lock()
