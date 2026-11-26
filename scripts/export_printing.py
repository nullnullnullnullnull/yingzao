"""Export only saved native production files; no web-side geometry generation."""
import json,zipfile
from pathlib import Path
from build_models import App,Part,ROOT
from export_web import DEST,copy_asset,mesh,zip_entry,thumbnail
from validate_complex import close_all
from register_production import assert_research_unchanged
from object_roles import assert_current_eligibility
from production_context import validate_all,validate_profile,context
import AssemblyApp

def process_assets():
 from validate_calibration_inputs import validate
 validate()
 return dict(process=json.loads((ROOT/'data/production/process.json').read_text()),processData=copy_asset(ROOT/'data/production/process.json'),measurements=copy_asset(ROOT/'data/production/measurements.csv'),calibrationGuide=copy_asset(ROOT/'docs/production/fdm-calibration.md'),featureGuide=copy_asset(ROOT/'docs/production/feature-screening.md'),featureReport=copy_asset(ROOT/'reports/issues/08.json'),pathReport=copy_asset(ROOT/'reports/issues/07.json'))

def calibration_package():
 index=json.loads((ROOT/'production/calibration/index.json').read_text());calzip=DEST/'files/fit-calibration-FreeCAD-STL.zip'
 with zipfile.ZipFile(calzip,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted((ROOT/'production/calibration').rglob('*')):
   if p.is_file() and not p.name.startswith('.') and p.suffix in ['.FCStd','.step','.stl','.json','.md','.png']:zip_entry(z,p.relative_to(ROOT).as_posix(),p.read_bytes())
  for p in [ROOT/'data/production/process.json',ROOT/'data/production/measurements.csv',ROOT/'docs/production/fdm-calibration.md']:zip_entry(z,p.relative_to(ROOT).as_posix(),p.read_bytes())
 return index,calzip

def package(ident,cfg,manifest):
 validate_all(ident,ROOT)
 path=DEST/'files'/f'{ident}-production-FreeCAD.zip'
 files=set()
 for p in (ROOT/'production'/ident).rglob('*'):
  if p.is_file() and not any(part.startswith('.') for part in p.relative_to(ROOT/'production'/ident).parts) and p.suffix in ['.FCStd','.step','.stl','.json','.md','.png']:files.add(p)
 for source in manifest['source_files']:
  p=ROOT/source;files.add(p)
  if p.parent.name==ident and p.parent.parent.name=='assemblies':
   files.add(p.parent/'README.md');files.add(p.parent/'bom.json')
  if p.parent.parent.name=='models':files.add(p.parent/'README.md')
 from shared_templates import dependency_closure
 for dep in dependency_closure([p for p in files if p.suffix=='.FCStd']):
  files.add(dep)
  if (dep.parent/'README.md').exists():files.add(dep.parent/'README.md')
  if (dep.parent/'parameters.json').exists():files.add(dep.parent/'parameters.json')
 files.add(ROOT/'data/shared-templates.json')
 for p in (ROOT/'docs').rglob('*.md'):files.add(p)
 files.add(ROOT/'data/production/process.json');files.add(ROOT/'data/production/measurements.csv')
 for name in ['profiles.json','policy.json','coverage.json','research-lock.json','research-lock.before-shared-templates.json',f'interfaces/{ident}.json']:files.add(ROOT/'data/production'/name)
 files.add(ROOT/'reports/production'/f'{ident}.json')
 files.add(ROOT/'reports/shared-templates-validation.json')
 for report in (ROOT/'reports').glob('shared-round-two-*.json'):
  if report.name!='shared-round-two-delivery.json':files.add(report)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(files):zip_entry(z,p.relative_to(ROOT).as_posix(),p.read_bytes())
  zip_entry(z,'打开生产试样.txt',f'保留目录。在FreeCAD1.1.4打开production/{ident}/{ident}-production.FCStd，默认总间隙0；{ident}-gap020.FCStd为0.2mm试样。PrintProfile参数以最终毫米计算，改后须重新导出。来源research版在assemblies和models。尚未进行设备和材料校准；不是整组装配顺序证明。\n')
 return 'generated/files/'+path.name

def export_printing(assemblies,parts):
 if not (ROOT/'production/ASM-001/manifest.json').exists():return None
 close_all();assert_research_unchanged();coverage=json.loads((ROOT/'data/production/coverage.json').read_text());uses={p['id']:p['uses'] for p in coverage['parts']}
 for p in parts:p['productionUses']=uses[p['id']]
 for a in assemblies:
  ident=a['id'];folder=ROOT/'production'/ident;manifest=json.loads((folder/'manifest.json').read_text());cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());report=json.loads((ROOT/'reports/production'/f'{ident}.json').read_text());reg=json.loads((folder/'interfaces.json').read_text());assert_current_eligibility(cfg,reg,ROOT);cfg={**cfg,'instances':reg['instances']}
  profiles=[dict(id='gap020',name='总间隙0.20mm试样',FitClearanceMm=.2,OutputScaleFactor=1,folder=folder/'gap020',cad=folder/f'{ident}-gap020.FCStd',report=report,pending=report['pending_pair_paths'])]
  for p in sorted((folder/'profiles').glob('*/profile.json')):
   if p.parent.name.startswith('.'):continue
   info=validate_profile(ident,p.parent,ROOT);profiles.append(dict(id=info['id'],name=info['id'],FitClearanceMm=info['FitClearanceMm'],OutputScaleFactor=info['OutputScaleFactor'],folder=p.parent,cad=next(p.parent.glob('*.FCStd')),report=info['validation'],pending=None))
  variants=[]
  for profile in profiles:
   d=App.openDocument(str(profile['cad']));d.recompute();shapes=[];instances=[]
   assert abs(d.PrintProfile.FitClearanceMm-profile['FitClearanceMm'])<1e-9 and abs(d.PrintProfile.OutputScaleFactor-profile['OutputScaleFactor'])<1e-9,'Saved CAD parameters differ from profile metadata'
   for item in cfg['instances']:
    shape=d.getObject(item['id']).Shape.copy();shapes.append(shape)
    original=next(i for i in a['instances'] if i['id']==item['id'])
    instances.append({**original,'mesh':mesh(shape,Path('meshes')/'production'/ident/profile['id']/f'{item["id"]}.json')})
   start={i['id']:d.getObject(i['id']).Shape.optimalBoundingBox(False).Center for i in cfg['instances']}
   d.PrintProfile.ExplodeStepMm=cfg['exploded_step_fen']*cfg['mm_per_fen']*profile['OutputScaleFactor'];d.recompute()
   for instance in instances:
    delta=d.getObject(instance['id']).Shape.optimalBoundingBox(False).Center-start[instance['id']];instance['explodeOffset']=[round(v,6) for v in delta]
   d.PrintProfile.ExplodeStepMm=0;d.recompute();b=Part.makeCompound(shapes).optimalBoundingBox(False)
   stl=DEST/'files'/f'{ident}-production-{profile["id"]}-STL.zip'
   with zipfile.ZipFile(stl,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted((profile['folder']/'parts').glob('*.stl')):zip_entry(z,f'{ident}/{profile["id"]}/'+p.name,p.read_bytes())
    metadata=dict(context=context(ident,ROOT),assembly=ident,profile=profile['id'],FitClearanceMm=profile['FitClearanceMm'],OutputScaleFactor=profile['OutputScaleFactor'],units='mm',printed=False,calibrated=False)
    zip_entry(z,'profile.json',json.dumps(metadata,ensure_ascii=False,indent=2)+'\n');zip_entry(z,'打印说明.txt','按profile.json区分总间隙与输出缩尺；坐标为总装坐标，各件需在切片器中放置。没有全局收缩或象脚补偿。不是设备已校准的生产定版。\n')
   preview=profile['folder']/'views.png'
   variants.append(dict(id=profile['id'],name=profile['name'],gapMm=profile['FitClearanceMm'],scaleFactor=profile['OutputScaleFactor'],bounds=[b.XLength,b.YLength,b.ZLength],instances=instances,preview=copy_asset(preview) if preview.exists() else a['preview'],pendingPairPaths=profile['pending'],calibrated=False,printed=False,downloads=dict(stlBundle='generated/files/'+stl.name,step=copy_asset(profile['folder']/f'{ident}.step'))))
   close_all()
  bundle=package(ident,cfg,manifest)
  a['production']=dict(regionalStrategies=[dict(interface=r['id'],part=r['male'],counterpart=r['female'],method=r['compensation_method'],gapFraction=r['clearance_fraction'],originalPart=r.get('automatic_assignment',{}).get('male'),reason=r.get('machining_reason')) for r in reg['contacts'] if r['male'] and r.get('compensation_method')],profiles=variants,downloads=dict(bundle=bundle,interfaces=copy_asset(folder/'interfaces.json'),report=copy_asset(ROOT/'reports/production'/f'{ident}.json'),notes=copy_asset(folder/'README.md')),summary=manifest['interface_summary'],excludedInstances=manifest.get('excluded_instances',[]),defaultZero=True,definition='最终毫米总间隙；相对双侧各半，单侧全部；先缩尺后补偿。',warning='默认生产排除关系块及未确认包络，属构件子集；局部侧壁试样；承压面/止挡保护，未分类接口和装配路径需复核；未实物校准。')
  print('PRINT WEB',ident,len(variants),'profiles',flush=True)
 index,calzip=calibration_package()
 result=dict(**process_assets(),calibrationBundle='generated/files/'+calzip.name,calibrationCount=len(index['fixtures']),calibrationReport=copy_asset(ROOT/'reports/production/calibration.json'),notes=copy_asset(ROOT/'docs/production/README.md'),coverage=copy_asset(ROOT/'data/production/coverage.json'),profiles=copy_asset(ROOT/'data/production/profiles.json'),researchFilesUnchanged=assert_research_unchanged(),calibrated=False)
 return result
