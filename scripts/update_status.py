"""One current snapshot from authoritative registrations; old reports stay history."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def collect(root=ROOT):
 root=Path(root);inputs={}
 def read(relative):
  p=root/relative;inputs[relative]=hashlib.sha256(p.read_bytes()).hexdigest();return json.loads(p.read_text())
 parts={s['id']:s for f in ['components.json','advanced-components.json','complex-components.json','historic-components.json'] for s in read('data/'+f)}
 configs=[read(p.relative_to(root).as_posix()) for p in sorted((root/'data/assemblies').glob('ASM-*.json'))]
 for cfg in configs:
  for ident,spec in cfg['special_components'].items():parts.setdefault(ident,spec)
 regs=[read('data/production/interfaces/'+c['id']+'.json') for c in configs];summary=sum((Counter(r['summary']) for r in regs),Counter());paths={}
 for c in configs:paths[c['id']]=read('reports/production/'+c['id']+'.json')['pending_pair_paths']
 summary.setdefault('pending_native_boolean_limit',0)
 continuous=read('reports/issues/07.json');features=read('reports/issues/08.json');buildings=read('reports/issues/15.json');process=read('data/production/process.json')
 def audit_current(report):
  return bool(report.get('source_sha256')) and all((root/p).is_file() and hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in report.get('source_sha256',{}).items())
 continuous_current=audit_current(continuous);features_current=audit_current(features)
 candidates=read('reports/envelopes/candidates.json');named=[read(p.relative_to(root).as_posix()) for p in sorted((root/'production').glob('ASM-*/profiles/*/profile.json')) if not p.parent.name.startswith('.')]
 return dict(schema=3,continuous_audit_current=continuous_current,continuous_pending_pairs=continuous['remaining'] if continuous_current else None,continuous_last_audited_pending_pairs=continuous['remaining'],feature_audit_current=features_current,feature_warning_instances=sum(r['screening'].startswith(('thin_','review_')) for r in features['instances']) if features_current else None,feature_last_audited_warning_instances=sum(r['screening'].startswith(('thin_','review_')) for r in features['instances']),building_cross_member_overlaps={r['variant']:r['positive_count'] for r in buildings['variants']},provisional_process=process,models=len(parts),standard_specs=sum('标准' in s.get('asset_class','') for s in parts.values()),assemblies=len(configs),research_instances=sum(len(c['instances']) for c in configs),production_instances=sum(len(r['instances']) for r in regs),research_only_instances=sum(len(c['instances']) for c in configs)-sum(len(r['instances']) for r in regs),shared_families=len({s['shared_template']['id'] for s in parts.values() if s.get('shared_template')}),shared_specs=sum(bool(s.get('shared_template')) for s in parts.values()),candidate_versions=len(candidates),interface_summary=dict(summary),pending_paths_by_assembly=paths,pending_pair_paths=sum(paths.values()),named_profiles=len(named),physical_printing_verified=False,calibrated=False,input_sha256=inputs)

def markdown(s):
 lines=['# 当前状态（由登记生成）','','本页由scripts/update_status.py生成；旧阶段数字仅属于各自历史记录，不与当前生产集合混用。','', '| 项目 | 当前值 |','| --- | --- |']
 for key,label in [('models','图录模型/规格'),('standard_specs','标准规格'),('assemblies','研究装配'),('research_instances','完整研究场景实例'),('production_instances','默认生产子集实例'),('research_only_instances','不进入默认生产的实例'),('shared_families','共享形制'),('shared_specs','共享规格'),('candidate_versions','独立候选版本'),('pending_pair_paths','未找到原离散直线插入路径的零件对'),('continuous_pending_pairs','连续平移专项复查仍待核的零件对'),('feature_warning_instances','当前FDM薄特征预警实例')]:lines.append(f'| {label} | {s[key] if s[key] is not None else "生产版本已变，待重查"} |')
 for key,value in s['interface_summary'].items():lines.append(f'| 接口状态：{key} | {value} |')
 for key,value in s['building_cross_member_overlaps'].items():lines.append(f'| 整殿全跨实例交叠：{key} | {value} |')
 lines+=['','物理打印、设备材料校准、整组锁定及承载均未验证。路径数量是原检查口径，连续路径与整组顺序另行记录。','', '[问题台账](open-issues.md) · [生产说明](production/README.md)','']
 return '\n'.join(lines)
def update(root=ROOT,check=False):
 root=Path(root);s=collect(root);payload=json.dumps(s,ensure_ascii=False,indent=2)+'\n';doc=markdown(s);p=root/'data/status/current.json';q=root/'docs/current-status.md'
 if check:assert p.read_text()==payload and q.read_text()==doc,'Current status is stale; run update_status.py'
 else:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(payload);q.write_text(doc)
 return s
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();print(json.dumps(update(check=a.check),ensure_ascii=False))
