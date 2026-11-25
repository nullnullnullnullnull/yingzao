"""Run independent native regressions, keep logs, and continue after failures."""
import subprocess,sys,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
checks=['audit_all_assets.py','test_envelope_contacts.py','validate_models.py','validate_advanced.py','validate_doukou.py','validate_upper_node.py','validate_complex.py','validate_historic.py','validate_production.py','validate_fit_coupons.py','validate_buildings.py','validate_rebuild_workflow.py']
def main():
 rows=[];folder=ROOT/'tmp/full-project';folder.mkdir(parents=True,exist_ok=True)
 for name in checks:
  start=time.monotonic();print('RUN',name,flush=True)
  with (folder/(name+'.log')).open('w') as f:p=subprocess.run([sys.executable,str(ROOT/'scripts'/name)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
  rows.append(dict(script=name,exit_code=p.returncode,elapsed_seconds=round(time.monotonic()-start,2),log=str((folder/(name+'.log')).relative_to(ROOT))));print('DONE',name,p.returncode,flush=True)
  (ROOT/'reports/project-native-validation.json').write_text(json.dumps(dict(checks=rows,all_passed=all(r['exit_code']==0 for r in rows),complete=len(rows)==len(checks)),ensure_ascii=False,indent=2)+'\n')
 if any(r['exit_code'] for r in rows):raise SystemExit(1)
if __name__=='__main__':main()
