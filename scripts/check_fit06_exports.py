"""Repeat maintained regional export guards at boundary and intermediate states."""
import json
from build_models import ROOT
from validate_production import open_saved,inspect_case
from validate_complex import close_all
from regional_fit_checks import validate

def main():
 rows=[]
 for ident in ['ASM-006','ASM-008','ASM-009']:
  reg=json.loads((ROOT/f'data/production/interfaces/{ident}.json').read_text());d,objects=open_saved(ROOT/f'production/{ident}/{ident}-production.FCStd',reg)
  for gap,scale in [(.3,.5),(0,2),(.15,1)]:
   inspect_case(d,objects,reg,gap,scale);result=validate(d,objects,reg,gap,scale);assert result
   rows.append(dict(assembly=ident,gap=gap,scale=scale,result=result));print('EXPORT GUARD',ident,gap,scale,flush=True)
  close_all()
 (ROOT/'reports/issues/06-repair/export-guard-validation.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
