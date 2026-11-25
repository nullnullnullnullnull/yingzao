"""Exercise actual successful export/replacement, then rejection without clobber."""
import hashlib,json,subprocess,sys,shutil
from build_models import ROOT
from production_context import validate_profile
from register_production import assert_research_unchanged
FOLDER=ROOT/'production/ASM-001/profiles/review-smoke'
def hashes():return {p.relative_to(FOLDER).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in FOLDER.rglob('*') if p.is_file()}
def export(gap):
 return subprocess.run([sys.executable,str(ROOT/'scripts/export_production_profile.py'),'--assembly','ASM-001','--gap',str(gap),'--name','review-smoke'],capture_output=True,text=True)
def main():
 assert not FOLDER.exists(),'Refuse to overwrite existing review-smoke profile'
 rows=[]
 try:
  for gap in [.15,.1]:
   p=export(gap);assert p.returncode==0,(p.stdout,p.stderr);x=validate_profile('ASM-001',FOLDER);assert x['FitClearanceMm']==gap;rows.append(dict(gap=gap,exported_and_reopened=True))
  before=hashes();p=export('nan');assert p.returncode!=0 and before==hashes(),'Invalid replacement changed valid profile'
  assert not list(FOLDER.parent.glob('.review-smoke-*')),'Transaction debris left'
  (ROOT/'reports/profile-transaction-validation.json').write_text(json.dumps(dict(successful_exports=rows,invalid_replacement_preserved_previous=True,temporary_profile_removed=True,research_lock_files=assert_research_unchanged()),ensure_ascii=False,indent=2)+'\n');print('PASS actual profile create/replace/reject; research unchanged')
 finally:
  if FOLDER.exists():shutil.rmtree(FOLDER)
if __name__=='__main__':main()
