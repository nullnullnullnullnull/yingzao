"""Publish independent native candidates and role-aware inventories."""
import json,zipfile
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import dependency_closure
from export_web import DEST,mesh,thumbnail,copy_asset,zip_entry,dump
from validate_complex import close_all

def bundle(path,name,extras):
 target=DEST/'files'/name
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  files=set(dependency_closure([path]))|set(extras)|{ROOT/'docs/envelopes-and-proxies.md',ROOT/'data/envelopes/evidence.json',ROOT/'reports/envelopes/candidates.json'}
  for dep in list(files):
   for n in ['README.md','parameters.json']:
    if (dep.parent/n).exists():files.add(dep.parent/n)
  for f in sorted(files):zip_entry(z,f.relative_to(ROOT).as_posix(),f.read_bytes())
  zip_entry(z,'打开候选.txt',f'保留全部目录，打开 {path.relative_to(ROOT)}。D级参数试探；默认源模型不变；不用于默认生产。\n')
 return 'generated/files/'+name

def export_candidates(parts,assemblies):
 close_all();pmap={p['id']:p for p in parts};amap={a['id']:a for a in assemblies}
 records=json.loads((ROOT/'reports/envelopes/candidates.json').read_text())
 for r in records:
  part=pmap[r['part']];a=amap[r['assembly']];path=ROOT/r['cad'];doc=App.openDocument(str(path));doc.recompute();s=doc.Stock.Shape;b=s.optimalBoundingBox(False)
  params=json.loads((path.parent/'parameters.json').read_text());thumb=Path('thumbs/candidates')/(part['id']+'.svg');thumbnail(s,DEST/thumb,part['name']+' D级候选')
  candidate=dict(id=r['id'],name='D级轮廓参数试探',grade='D',version='candidate-d1',status='D级参数试探 · 非实测复原',geometryScope='头身尾逻辑区段；未复原雕形、翼宽、尾榫；原版保留。',bounds=[b.XLength,b.YLength,b.ZLength],mesh=mesh(s,Path('meshes/candidates')/(part['id']+'.json')),preview=copy_asset(path.parent/'views.png'),thumbnail='generated/'+thumb.as_posix(),notes=copy_asset(path.parent/'README.md'),parameters=[dict(key=k,label=k,value=v,unit='倍' if k=='OutputScale' else 'mm',description=params['descriptions'].get(k,'沿用旧包络；D级研究参数')) for k,v in params['values'].items()],downloads=dict(FCStd=copy_asset(path),step=copy_asset(path.with_suffix('.step')),stl=copy_asset(path.with_suffix('.stl')),bundle=bundle(path,part['id']+'-candidate-FreeCAD.zip',[path.with_suffix('.step'),path.with_suffix('.stl')])))
  part['researchVersions']=[candidate];close_all()
  source=ROOT/r['assembly_cad'];d=App.openDocument(str(source));d.recompute();instances=[];shapes=[]
  for old in a['instances']:
   shape=d.getObject(old['id']).Shape.copy();shapes.append(shape);instances.append({**old,'mesh':mesh(shape,Path('meshes/candidates')/a['id']/(old['id']+'.json'))})
  before={i['id']:d.getObject(i['id']).Shape.optimalBoundingBox(False).Center for i in instances};d.Layout.ExplodeStepMm=17.5;d.recompute()
  for i in instances:i['explodeOffset']=[round(v,6) for v in d.getObject(i['id']).Shape.optimalBoundingBox(False).Center-before[i['id']]]
  b=Part.makeCompound(shapes).optimalBoundingBox(False);d.Layout.ExplodeStepMm=0;d.recompute()
  a['researchVersions']=[dict(id=r['id'],name='D级耍头候选装配对照',grade='D',version='candidate-d1',status='候选装配对照 · 继承D级研究切口',bounds=[b.XLength,b.YLength,b.ZLength],instances=instances,preview=copy_asset(source.parent/'views.png'),downloads=dict(bundle=bundle(source,a['id']+'-candidate-FreeCAD.zip',[])))]
  close_all()
 for a in assemblies:
  a['componentBom']=[b for b in a['bom'] if pmap[b['part']]['objectRole']!='relationship_proxy'];a['auxiliaryBom']=[b for b in a['bom'] if pmap[b['part']]['objectRole']=='relationship_proxy']
  folder=ROOT/'assemblies'/a['id'];inventory=dict(assembly=a['id'],scene=a['bom'],components=a['componentBom'],auxiliaries=a['auxiliaryBom'],warning='components包括未确认包络，非历史总件数；默认生产资格另见manifest')
  if a['id'] in {r['assembly'] for r in records}:
   path=ROOT/'data/envelopes'/f'{a["id"]}-inventory.json';path.write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n');a['downloads']['roleInventory']=copy_asset(path)
