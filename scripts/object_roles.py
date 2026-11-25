"""Independent research roles; never infer historic identity from a box shape."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def specifications(root=ROOT):return {p['id']:p for p in json.loads((Path(root)/'data/historic-components.json').read_text())}
def role(part):return specifications().get(part,{}).get('object_role','component_research')
def eligible(part):
 s=specifications().get(part,{})
 return s.get('object_role','component_research')=='component_research' and s.get('manufacturing_role','component_trial')=='component_trial'
def split_instances(items,root=ROOT):
 specs=specifications(root);included=[];excluded=[]
 for i in items:
  r=specs.get(i['part'],{}).get('object_role','component_research')
  permitted=specs.get(i['part'],{}).get('manufacturing_role','component_trial')=='component_trial'
  if r=='component_research' and permitted:included.append(i)
  else:excluded.append(dict(instance=i['id'],part=i['part'],object_role=r,reason='关系辅助对象不是真实构件' if r=='relationship_proxy' else '未核完整形制的包络不进入默认生产' if r=='envelope' else '生产资格标记排除'))
 return included,excluded

def assert_current_eligibility(cfg,registry,root=ROOT):
 """Role changes require registration, even if no CAD bytes have changed."""
 included,excluded=split_instances(cfg['instances'],root)
 assert [i['id'] for i in included]==[i['id'] for i in registry['instances']], 'Object roles changed; re-register production interfaces and rebuild'
 assert excluded==registry.get('excluded_instances',[]), 'Production exclusion reasons changed; re-register and rebuild'
 return included
