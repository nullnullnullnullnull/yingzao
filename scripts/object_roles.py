"""Independent research roles; never infer historic identity from a box shape."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def specifications():return {p['id']:p for p in json.loads((ROOT/'data/historic-components.json').read_text())}
def role(part):return specifications().get(part,{}).get('object_role','component_research')
def eligible(part):return role(part)=='component_research'
def split_instances(items):
 specs=specifications();included=[];excluded=[]
 for i in items:
  r=specs.get(i['part'],{}).get('object_role','component_research')
  if r=='component_research':included.append(i)
  else:excluded.append(dict(instance=i['id'],part=i['part'],object_role=r,reason='关系辅助对象不是真实构件' if r=='relationship_proxy' else '未核完整形制的包络不进入默认生产'))
 return included,excluded

def assert_current_eligibility(cfg,registry):
 """Role changes require registration, even if no CAD bytes have changed."""
 included,excluded=split_instances(cfg['instances'])
 assert [i['id'] for i in included]==[i['id'] for i in registry['instances']], 'Object roles changed; re-register production interfaces and rebuild'
 assert excluded==registry.get('excluded_instances',[]), 'Production exclusion reasons changed; re-register and rebuild'
 return included
