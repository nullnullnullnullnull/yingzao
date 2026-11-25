"""Pure metadata guards for named production trials; no CAD is opened or saved."""
import copy,hashlib,json,math,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCHEMA=2

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def cad_parameters(path):
 with zipfile.ZipFile(path) as z:r=ET.fromstring(z.read('Document.xml'))
 props=r.find("./ObjectData/Object[@name='PrintProfile']/Properties")
 assert props is not None,'Missing native PrintProfile'
 values={p.get('name'):list(p)[0].get('value') for p in props if len(p)}
 return values

def context(ident,root=ROOT):
 root=Path(root);folder=root/'production'/ident;regpath=root/'data/production/interfaces'/f'{ident}.json';reg=read(regpath);cfg=read(root/'data/assemblies'/f'{ident}.json');manifest=read(folder/'manifest.json')
 from object_roles import assert_current_eligibility,split_instances
 assert_current_eligibility(cfg,reg,root)
 assert sha(folder/'interfaces.json')==sha(regpath),'Saved/current interface registries differ; rebuild production'
 assert cad_parameters(folder/f'{ident}-production.FCStd')['InterfaceRegistrySHA256']==sha(regpath),'Stale base CAD registry stamp'
 assert manifest['registry_sha256']==sha(regpath) and manifest['source_files']==reg['source_files'],'Stale production manifest'
 specs={s['id']:s for s in read(root/'data/historic-components.json')}
 included,_=split_instances(cfg['instances'],root)
 assert included==reg['instances'],'Instance placement or metadata changed; re-register and rebuild'
 for path,digest in reg['source_files'].items():assert sha(root/path)==digest,('Stale research source',path)
 policy=read(root/'data/production/policy.json')
 from production_policy import apply
 assert apply(copy.deepcopy(reg),policy)==reg,'Registry does not match current machining policy; re-register and rebuild'
 local_policy=policy.get('disabled_males',{}).get(ident,{})
 if policy.get('disabled_interfaces',{}).get(ident) or policy.get('interface_overrides',{}).get(ident):
  local_policy=dict(disabled_males=local_policy,disabled_interfaces=policy.get('disabled_interfaces',{}).get(ident,{}),regional_source_files=policy.get('regional_source_files',{}).get(ident))
  if policy.get('interface_overrides',{}).get(ident):local_policy['interface_overrides']=policy['interface_overrides'][ident]
 roles=[dict(id=i['id'],part=i['part'],role=specs.get(i['part'],{}).get('object_role','component_research'),manufacturing_role=specs.get(i['part'],{}).get('manufacturing_role','component_trial')) for i in cfg['instances']]
 return dict(schema=SCHEMA,assembly=ident,policy=local_policy,registry_sha256=sha(regpath),base_cad_sha256=sha(folder/f'{ident}-production.FCStd'),source_files=reg['source_files'],roles=roles,eligible_instances=[i['id'] for i in reg['instances']],excluded_instances=reg.get('excluded_instances',[]))

def seal(folder,ident,root=ROOT):
 folder=Path(folder);return dict(context=context(ident,root),outputs={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.suffix in ['.FCStd','.step','.stl','.png']})

def validate_profile(ident,folder,root=ROOT):
 folder=Path(folder);info=read(folder/'profile.json');assert info.get('context')==context(ident,root),'Named profile is stale or legacy; regenerate it'
 for key,lo,hi in [('FitClearanceMm',0,1),('OutputScaleFactor',.1,10)]:assert isinstance(info.get(key),(int,float)) and math.isfinite(info[key]) and lo<=info[key]<=hi,('Invalid profile parameter',key)
 assert info['assembly']==ident and info.get('BlindDepthAllowanceMm',0)==0
 expected=set(info['context']['eligible_instances']);actual={p.stem for p in (folder/'parts').glob('*.stl')};assert actual==expected,'STL inventory differs from eligible instances'
 actual_outputs={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.suffix in ['.FCStd','.step','.stl','.png']}
 assert actual_outputs==info.get('outputs'),'Named profile output payloads changed or incomplete'
 assert len(list(folder.glob('*.FCStd')))==1,'Ambiguous profile CAD'
 native=cad_parameters(next(folder.glob('*.FCStd')))
 for key in ['FitClearanceMm','OutputScaleFactor','BlindDepthAllowanceMm']:assert abs(float(native[key])-info.get(key,0))<1e-9,('CAD/metadata parameter mismatch',key)
 assert native['InterfaceRegistrySHA256']==info['context']['registry_sha256'],'Profile CAD has stale interfaces'
 return info

def validate_all(ident,root=ROOT):
 paths=sorted((Path(root)/'production'/ident/'profiles').glob('*/profile.json'))
 return [validate_profile(ident,p.parent,root) for p in paths if not p.parent.name.startswith('.')]
