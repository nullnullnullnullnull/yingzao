"""Publish independent native candidates and role-aware inventories."""
import argparse,json,zipfile
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import dependency_closure
from export_web import DEST,mesh,thumbnail,copy_asset,zip_entry,dump
from validate_complex import close_all

def bundle(path,name,extras):
 target=DEST/'files'/name
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  files=set(dependency_closure([path]))|set(extras)|{ROOT/'docs/envelopes-and-proxies.md',ROOT/'docs/open-issues.md',ROOT/'data/envelopes/evidence.json',ROOT/'reports/envelopes/candidates.json'}
  for dep in list(files):
   for n in ['README.md','parameters.json']:
    if (dep.parent/n).exists():files.add(dep.parent/n)
  for f in sorted(files):zip_entry(z,f.relative_to(ROOT).as_posix(),f.read_bytes())
  zip_entry(z,'打开候选.txt',f'保留全部目录，打开 {path.relative_to(ROOT)}。D级参数试探；默认源模型不变；不用于默认生产。\n')
 return 'generated/files/'+name

def export_candidates(parts,assemblies):
 close_all();pmap={p['id']:p for p in parts};amap={a['id']:a for a in assemblies}
 records=json.loads((ROOT/'reports/envelopes/candidates.json').read_text());audits=json.loads((ROOT/'reports/envelopes/validation.json').read_text())['assemblies']
 for model in parts+assemblies:model.pop('researchVersions',None)
 for r in records:
  tag='' if r['id']=='profile-d1' else '-'+r['id']
  audit=next((a for a in audits if a['assembly']==r['assembly'] and a['candidate']==r['id']),None)
  preserved=audit is not None and audit.get('contact_review_status')=='preserved'
  warning='原研究接触足迹复核通过；仍为D级试探，非历史形制定稿或生产版。' if preserved else '旧D1候选：存在接触足迹变化，需复核；保留作对照，不进入生产。'
  label='D2 · 保留原接触区' if r['id']=='profile-d2' else '旧D1 · 接触待核'
  part=pmap[r['part']];a=amap[r['assembly']];path=ROOT/r['cad'];doc=App.openDocument(str(path));doc.recompute();s=doc.Stock.Shape;b=s.optimalBoundingBox(False)
  params=json.loads((path.parent/'parameters.json').read_text());thumb=Path('thumbs/candidates')/(part['id']+tag+'.svg');thumbnail(s,DEST/thumb,part['name']+' D级候选')
  candidate=dict(id=r['id'],name=label,grade='D',version=r['id'].replace('profile','candidate'),status=label+' · 非实测复原',contactWarning=warning,contactReviewStatus='preserved' if preserved else 'needs_review',geometryScope='头身尾逻辑区段；未复原雕形、翼宽、尾榫；原版保留。',bounds=[b.XLength,b.YLength,b.ZLength],mesh=mesh(s,Path('meshes/candidates')/(part['id']+tag+'.json')),preview=copy_asset(path.parent/'views.png'),thumbnail='generated/'+thumb.as_posix(),notes=copy_asset(path.parent/'README.md'),parameters=[dict(key=k,label=k,value=v,unit='倍' if k=='OutputScale' else 'mm',description=params['descriptions'].get(k,'沿用旧包络；D级研究参数')) for k,v in params['values'].items()],downloads=dict(FCStd=copy_asset(path),step=copy_asset(path.with_suffix('.step')),stl=copy_asset(path.with_suffix('.stl')),bundle=bundle(path,part['id']+tag+'-candidate-FreeCAD.zip',[path.with_suffix('.step'),path.with_suffix('.stl')])))
  part.setdefault('researchVersions',[]).append(candidate);close_all()
  source=ROOT/r['assembly_cad'];d=App.openDocument(str(source));d.recompute();instances=[];shapes=[]
  for old in a['instances']:
   shape=d.getObject(old['id']).Shape.copy();shapes.append(shape);instances.append({**old,'mesh':mesh(shape,Path('meshes/candidates')/(a['id']+tag)/(old['id']+'.json'))})
  before={i['id']:d.getObject(i['id']).Shape.optimalBoundingBox(False).Center for i in instances};d.Layout.ExplodeStepMm=17.5;d.recompute()
  for i in instances:i['explodeOffset']=[round(v,6) for v in d.getObject(i['id']).Shape.optimalBoundingBox(False).Center-before[i['id']]]
  b=Part.makeCompound(shapes).optimalBoundingBox(False);d.Layout.ExplodeStepMm=0;d.recompute()
  a.setdefault('researchVersions',[]).append(dict(id=r['id'],name=label+' · 装配对照',grade='D',version=r['id'].replace('profile','candidate'),status=label+' · 继承D级研究切口',contactWarning=warning,contactReviewStatus='preserved' if preserved else 'needs_review',bounds=[b.XLength,b.YLength,b.ZLength],instances=instances,preview=copy_asset(source.parent/'views.png'),downloads=dict(bundle=bundle(source,a['id']+tag+'-candidate-FreeCAD.zip',[]))))
  close_all()
 for a in assemblies:
  a['componentBom']=[b for b in a['bom'] if pmap[b['part']]['objectRole']!='relationship_proxy'];a['auxiliaryBom']=[b for b in a['bom'] if pmap[b['part']]['objectRole']=='relationship_proxy']
  folder=ROOT/'assemblies'/a['id'];inventory=dict(assembly=a['id'],scene=a['bom'],components=a['componentBom'],auxiliaries=a['auxiliaryBom'],warning='components包括未确认包络，非历史总件数；默认生产资格另见manifest')
  if a['id'] in {r['assembly'] for r in records}:
   path=ROOT/'data/envelopes'/f'{a["id"]}-inventory.json';path.write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n');a['downloads']['roleInventory']=copy_asset(path)


def sync_documents(catalog):
 from update_status import update
 update(ROOT)
 from export_printing import process_assets,calibration_package
 catalog['printing'].update(process_assets());calibration_package()
 extra_docs=[('reports/issues/06-repair/final-validation.json','06专项最终检查'),('docs/production/fit06-repair.md','11个区域补偿修复与验收'),('docs/remaining-issues.md','本轮剩余问题完整清单'),('docs/production/assembly-paths.md','连续路径复查'),('docs/production/feature-screening.md','薄壁与最小特征筛查'),('docs/production/fdm-calibration.md','FDM暂定工艺与实测校准'),('docs/production/parameter-boundaries.md','参数边界'),('docs/basic-detail-review.md','基础细部与八等材'),('docs/cases/evidence-review.md','四案例证据复核'),('docs/cases/head-and-tail-review.md','耍头与昂尾复核'),('docs/ang-joint-review.md','上昂与长昂口径')]
 for path,title in [('reports/full-project-validation.json','全项目检查汇总'),('reports/issues/16.json','实际浏览器检查'),('reports/print-envelope-screening.json','生产件精确包络')]:
  if (ROOT/path).exists():extra_docs.append((path,title))
 for path,title in extra_docs:
  url=copy_asset(ROOT/path)
  if not any(d['url']==url for d in catalog['docs']):catalog['docs'].append(dict(title=title,url=url))
 for path,title in [('docs/envelopes-and-proxies.md','耍头候选与关系辅助对象'),('docs/open-issues.md','统一问题台账'),('docs/buildings/intersection-review.md','整殿全范围交叠普查'),('reports/issues/15.json','整殿扩展普查汇总'),('docs/current-status.md','当前登记汇总'),('docs/rebuild-workflow.md','初始化与日常重建'),('reports/rebuild-workflow-validation.json','防覆盖与隔离重建检查'),('reports/envelopes/validation.json','候选接触与支承检查')]:
  url=copy_asset(ROOT/path)
  if not any(d['url']==url for d in catalog['docs']):catalog['docs'].append(dict(title=title,url=url))
 # Production packages include the complete documentation tree; rebuild their
 # metadata from authoritative sources when new issue documents are added.
 from export_printing import package
 for a in catalog.get('assemblies',[]):
  ident=a['id'];cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());manifest=json.loads((ROOT/'production'/ident/'manifest.json').read_text());package(ident,cfg,manifest)
 # Historic research bundles must include the role notes linked by their cards.
 for a in catalog.get('assemblies',[]):
  if not a.get('researchVersions'):continue
  path=ROOT/'web'/a['downloads']['bundle'];temp=path.with_suffix('.notes-tmp')
  with zipfile.ZipFile(path) as old:entries={i.filename:(i,old.read(i)) for i in old.infolist()}
  with zipfile.ZipFile(temp,'w') as z:
   for name,(info,payload) in entries.items():z.writestr(info,payload)
   for relative in ['docs/envelopes-and-proxies.md','docs/open-issues.md']:
    if relative not in entries:zip_entry(z,relative,(ROOT/relative).read_bytes())
  temp.replace(path)
 from refresh_web_documentation import synchronize
 synchronize()

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--reports-only',action='store_true');args=parser.parse_args()
 catalog=json.loads((DEST/'catalog.json').read_text())
 if not args.reports_only:export_candidates(catalog['parts'],catalog['assemblies'])
 sync_documents(catalog);dump(DEST/'catalog.json',catalog)
