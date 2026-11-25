"""Exercise CLI rejection and inspect all current data without modifying models."""
import hashlib,json,subprocess,sys
from pathlib import Path
from parameter_rules import validate_parameters
ROOT=Path(__file__).resolve().parents[1]
def snapshot():
 return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for name in ['models','assemblies','production'] for p in (ROOT/name).rglob('*') if p.is_file()}
def main():
 specs={s['id']:s for f in ROOT.joinpath('data').glob('*components.json') for s in json.loads(f.read_text())}
 for f in (ROOT/'data/assemblies').glob('ASM-*.json'):
  for ident,s in json.loads(f.read_text())['special_components'].items():specs.setdefault(ident,s)
 for ident,s in specs.items():validate_parameters(dict(s,id=ident))
 before=snapshot();rows=[]
 for gap,scale in [('nan','1'),('inf','1'),('-.1','1'),('1.01','1'),('.2','nan'),('.2','.09'),('.2','10.01')]:
  p=subprocess.run([sys.executable,str(ROOT/'scripts/export_production_profile.py'),'--assembly','ASM-001','--name','invalid-boundary-test','--gap',gap,'--scale',scale],text=True,capture_output=True)
  if p.returncode==0 or 'ValueError' not in p.stderr:raise AssertionError((gap,scale,p.stdout,p.stderr))
  rows.append(dict(gap=gap,scale=scale,rejected=True))
 assert snapshot()==before,'invalid CLI modified authoritative assets'
 out=dict(issue='10',status='partial',current_specs_checked=len(specs),invalid_cli_cases=rows,no_invalid_output_written=True,necessary_constraints_only=True,gui_arbitrary_edits_guarded=False,continuous_domain_certified=False,remaining='GUI arbitrary edits and all family shape controls require native recomputation; historical detail variations not finalized')
 (ROOT/'reports/issues/10.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS',len(specs),'specs; seven actual CLI rejections; all source/output hashes unchanged')
if __name__=='__main__':main()
