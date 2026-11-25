"""Migrate the approved twelve historic variants plus two public defaults.

Snapshots are temporary comparison inputs, never authoritative deliverables.
Use --snapshot BEFORE migration, then --migrate and independent validation.
"""
import argparse,json,hashlib,shutil
from pathlib import Path
from build_models import App,Part,ROOT,render
from build_doukou import export_step
from validate_complex import close_all
from shared_templates import VARIANTS,CASE_IDS,FAMILIES,result,make_link,build_families,template_path,dependency_closure
import AssemblyApp,MeshPart
BASE=ROOT/'tmp/shared-merge-before'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def snapshot():
 BASE.mkdir(parents=True,exist_ok=True)
 if not (BASE/'source-hashes.json').exists():dump(BASE/'source-hashes.json',{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'models').glob('*/*.FCStd')})
 for ident in VARIANTS:
  source=ROOT/'models'/ident/(ident+'.FCStd');target=BASE/(ident+'.FCStd')
  if not target.exists():shutil.copyfile(source,target)
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];folder=BASE/ident
  if folder.exists():continue
  folder.mkdir();doc=App.openDocument(str(ROOT/'assemblies'/ident/(ident+'.FCStd')));doc.recompute()
  for item in cfg['instances']:doc.getObject(item['id']).Shape.exportBrep(str(folder/(item['id']+'.brep')))
  close_all()
 print('SNAPSHOT COMPLETE',flush=True)
def migrate():
 from workflow_metadata import reject_completed_migration
 reject_completed_migration(ROOT,VARIANTS,1)
 assert all((BASE/(i+'.FCStd')).exists() for i in VARIANTS)
 build_families()
 for ident,family in VARIANTS.items():
  old=App.openDocument(str(BASE/(ident+'.FCStd')));original=result(old);nominal=original.Shape.copy();name=original.Name
  folder=ROOT/'models'/ident;doc=App.newDocument(ident.replace('-','_'));doc.Label=old.Label;stage=folder/('.'+ident+'-staging.FCStd');doc.saveAs(str(stage));link=make_link(doc,ident,old.Params,name)
  assert nominal.cut(link.Shape).Volume+link.Shape.cut(nominal).Volume<1e-5,(ident,'geometry changed')
  doc.saveAs(str(folder/(ident+'.FCStd')))
  out=ROOT/'exports'/ident;export_step(link.Shape,out/(ident+'.step'));mesh=MeshPart.meshFromShape(Shape=link.Shape,LinearDeflection=.06,AngularDeflection=.2,Relative=False);assert mesh.isSolid();mesh.write(str(out/(ident+'.stl')))
  render(link.Shape,ROOT/'previews'/ident/'views.png',ident+' | SHARED PARAMETRIC VARIANT | v0.2')
  close_all();stage.unlink(missing_ok=True)
  card=folder/'README.md';text=card.read_text().split('\n## 共享形制与独立尺寸')[0];text=text.replace('专用参数研究模板，未加工、未实物验证。','可复用标准形制的建筑尺寸规格，未加工、未实物验证。').replace('类别：专用模型','类别：标准构件').replace('模型版本：0.1.0','模型版本：0.2.0').replace('版本0.1.0','版本0.2.0')
  text+='\n## 共享形制与独立尺寸\n\n几何版本0.2.0。共享模板：'+family+'；模板源文件位于models/templates/'+family+'/'+family+'.FCStd。原生FreeCAD Tracking链接保留独立Params规格，修改一个建筑的尺寸不会修改其他规格。不是按整体缩放管理尺寸。\n\n源文件必须连同共享模板下载；网页提供完整FreeCAD依赖包。历史尺寸、出处与证据分级仍属于本规格；共享几何不代表实物形制已核验。修改几何后须重新核对装配切口与生产补偿。\n'
  if ident in CASE_IDS and family=='STD-DOU-CROSS':text+='\n本规格两个方向使用相同收分，BottomWidth由Width-Length+BottomLength约束；需要不同收分时不能沿用该形制。\n'
  card.write_text(text);print('MERGED',ident,family,flush=True)
 for file in ['historic-components.json','components.json','complex-components.json']:
  path=ROOT/'data'/file;data=json.loads(path.read_text())
  for spec in data:
   if spec['id'] not in VARIANTS:continue
   ident=spec['id'];family=VARIANTS[ident];spec['shared_template']=dict(id=family,source=template_path(family).relative_to(ROOT).as_posix(),default_spec=FAMILIES[family]['prototype'],role='建筑尺寸规格' if ident in CASE_IDS else '通用默认规格');spec['version']='0.2.0'
   if ident in CASE_IDS:spec['asset_class']='标准构件';spec['geometry_scope']='共享标准形制的建筑尺寸规格；未加工，内部接头含暂拟'
  dump(path,data)
 mappings={i:dict(family=f,source=template_path(f).relative_to(ROOT).as_posix()) for i,f in VARIANTS.items()};dump(ROOT/'data/shared-templates.json',dict(version=1,case_variants=list(CASE_IDS),variants=mappings,canonical_geometry_unit='mm',historical_evidence_retained=True))
 for family in FAMILIES:
  (template_path(family).parent/'README.md').write_text('# '+family+'\n\n可复用原生FreeCAD参数形制。Configuration输入为物理毫米与独立OutputScale；通过Tracking链接生成独立规格。Params是内部单位适配，不是新历史材等。源树使用原生草图/放样/布尔或Box，href仅引用用户输入，不读取几何反馈。\n\n适用范围为本轮已检查规格；不保证任意参数组合有效。依赖与验证见docs/shared-templates.md。\n')
 print('MIGRATION MODELS COMPLETE',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--snapshot',action='store_true');p.add_argument('--migrate',action='store_true');a=p.parse_args()
 if a.snapshot:snapshot()
 if a.migrate:migrate()
