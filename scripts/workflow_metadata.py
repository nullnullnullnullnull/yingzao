"""Read-only metadata preflights shared by initialization and rebuild commands."""
import json
from pathlib import Path

class WorkflowError(ValueError):pass

def records(root):
 result={}
 for name in ['components.json','complex-components.json','historic-components.json']:
  for spec in json.loads((Path(root)/'data'/name).read_text()):
   if spec['id'] in result:raise WorkflowError('Duplicate component ID: '+spec['id'])
   result[spec['id']]=spec
 return result

def validate_spec(spec,root):
 from parameter_rules import validate_parameters
 validate_parameters(spec)
 for key in ['id','name','asset_class','parameters','evidence','source_pages','assumptions']:
  if key not in spec:raise WorkflowError(f'{spec.get("id")}: missing {key}')
 mapping=json.loads((Path(root)/'data/shared-templates.json').read_text())['variants'];expected=mapping.get(spec['id']);shared=spec.get('shared_template')
 if expected:
  if not shared or shared.get('id')!=expected['family'] or shared.get('source')!=expected['source']:raise WorkflowError(spec['id']+': shared metadata missing or inconsistent; refuse legacy geometry fallback')
  if not spec.get('version') or not shared.get('default_spec') or not shared.get('role'):raise WorkflowError(spec['id']+': missing shared version/specification identity')
  if spec['asset_class'] not in ['标准构件','可复用标准构件']:raise WorkflowError(spec['id']+': shared specification must retain current standard classification')
 elif shared:raise WorkflowError(spec['id']+': unregistered shared family; use an explicit migration')
 if spec['id'].endswith(('-SUPPORT','-SHUA')):
  for key in ['object_role','geometry_family','evidence_scope','manufacturing_role']:
   if not spec.get(key):raise WorkflowError(spec['id']+': missing role metadata '+key)
  proxy=spec['id'].endswith('-SUPPORT')
  if spec['object_role']!=('relationship_proxy' if proxy else 'envelope') or spec['asset_class']!=('研究辅助对象' if proxy else '专用模型'):raise WorkflowError(spec['id']+': role/classification mismatch')
  if spec['manufacturing_role']!=('excluded_proxy' if proxy else 'research_sample_only'):raise WorkflowError(spec['id']+': manufacturing eligibility mismatch')

def validate_historic(root):
 specs=json.loads((Path(root)/'data/historic-components.json').read_text());ids=[s['id'] for s in specs]
 if len(ids)!=len(set(ids)):raise WorkflowError('Duplicate historic component IDs')
 expected=set(json.loads((Path(root)/'data/shared-templates.json').read_text())['case_variants'])
 if not expected.issubset(ids):raise WorkflowError('Historic registry lost shared specifications: '+', '.join(sorted(expected-set(ids))))
 for spec in specs:validate_spec(spec,root)
 return specs

def reject_completed_migration(root,ids,target_version):
 mapping=Path(root)/'data/shared-templates.json'
 version=json.loads(mapping.read_text()).get('version',0) if mapping.exists() else 0
 if version>=target_version:raise WorkflowError('Migration version already applied; use ordinary rebuild commands, not historical migration scripts')
 current=records(root)
 repeated=[i for i in ids if current.get(i,{}).get('shared_template')]
 if repeated:raise WorkflowError('Migration already applied; refuse to overwrite current classifications/families. Use the ordinary rebuild entry point. Affected: '+', '.join(sorted(repeated)))
