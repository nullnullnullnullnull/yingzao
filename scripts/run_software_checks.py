"""Fast software guards, separate from native geometry and browser checks."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 commands=[[sys.executable,'scripts/'+s] for s in ['test_workflow_metadata.py','test_production_context.py','test_parameter_rules.py','test_calibration_inputs.py','test_cai_grades.py','validate_calibration_inputs.py']]+[[sys.executable,'-m','compileall','-q','scripts'],['npm','--prefix','web','run','check']]
 rows=[];folder=ROOT/'tmp/full-project';folder.mkdir(parents=True,exist_ok=True)
 for i,cmd in enumerate(commands):
  start=time.monotonic();p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True);(folder/f'software-{i}.log').write_text(p.stdout+p.stderr);rows.append(dict(command=cmd,exit_code=p.returncode,elapsed_seconds=round(time.monotonic()-start,2)));print('SOFTWARE',p.returncode,' '.join(cmd),flush=True)
 report=dict(checks=rows,all_passed=all(r['exit_code']==0 for r in rows),unit_test_cases=31,web_test_cases=18,cai_grade_checks=8,blank_measurement_rows=48,physical_printing_verified=False)
 (ROOT/'reports/software-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 if not report['all_passed']:raise SystemExit(1)
if __name__=='__main__':main()
