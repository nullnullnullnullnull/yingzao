"""Bind three approved native repairs to current delivered source and evidence."""
import json,hashlib
from pathlib import Path
from issue_evidence import check_inputs
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 baseline=read('reports/issues/06-repair/baseline.json');policy=read('data/production/policy.json');affected=['ASM-006','ASM-008','ASM-009'];preserved=[]
 for p,h in baseline.items():
  if p=='data/status/current.json' or p.startswith('data/production/') or any(p.startswith('production/'+i+'/') for i in affected):continue
  assert sha(ROOT/p)==h,('Outside repair scope changed',p);preserved.append(p)
 lock=read('data/production/research-lock.json')
 for p,h in lock.items():assert sha(ROOT/p)==h,p
 recovered=0;overrides=0;receipts={}
 for ident in affected:
  r=read(f'reports/issues/06-repair/{ident}-validation.json');assert r['all_checks_passed'] and r['promoted'] and r['saved_roundtrip_verified'] and len(r['matrix_cases'])==22
  for p,h in r['validated_output_sha256'].items():assert sha(ROOT/'production'/ident/p)==h,p
  for p,h in r['source_sha256'].items():assert sha(ROOT/p)==h,p
  recovered+=len(r['recovered_interfaces']);overrides+=len(policy['interface_overrides'][ident]);receipts[ident]=dict(states=22,outputs=len(r['validated_output_sha256']),recovered=r['recovered_interfaces'],additional_existing=r.get('supplemental_interfaces',[]))
 assert recovered==11 and overrides==20
 regs=[read(f'data/production/interfaces/ASM-{n:03}.json') for n in range(1,10)];supported=sum(r['summary'].get('supported_planar_transverse_wall',0) for r in regs);pending=sum(r['summary'].get('pending_native_boolean_limit',0) for r in regs);assert supported==900 and pending==0
 for p in ['reports/issues/07.json','reports/issues/08.json','reports/issues/13.json','reports/print-envelope-screening.json']:check_inputs(read(p))
 guards=read('reports/issues/06-repair/export-guard-validation.json');assert len(guards)==9 and all(r['result']['protected_cores_preserved'] for r in guards)
 named=read('reports/issues/06-repair/named-export-validation.json');assert named['profile_validated'] and not (ROOT/'production/ASM-008/profiles/fit06-smoke').exists()
 out=dict(all_passed=True,research_lock_files_unchanged=len(lock),baseline_files_outside_repair_scope_unchanged=len(preserved),receipts=receipts,recovered_regions=11,reworked_existing_regions=9,supported_regions=supported,pending_native_boolean_regions=pending,export_guard_cases=len(guards),temporary_named_export_verified=True,continuous_paths_remaining=read('reports/issues/07.json')['remaining'],thin_feature_warning_instances=sum(r['screening'].startswith(('thin_','review_')) for r in read('reports/issues/08.json')['instances']),physical_printing_verified=False,continuous_parameter_domain_certified=False)
 (ROOT/'reports/issues/06-repair/final-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
