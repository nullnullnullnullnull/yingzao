"""Review adopted dimensions without promoting case-level evidence to part detail."""
import json,hashlib
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 rows=[];fingerprints={}
 for key in ['ZG','DL','BG','FG']:
  path=ROOT/'data/cases'/f'{key}.json';case=json.loads(path.read_text());fingerprints[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
  for name,e in case['evidence'].items():
   if e['grade'] not in 'ABCD' or not e.get('source') or not e.get('note'):raise ValueError((key,name,'incomplete evidence'))
  rows.append(dict(case=key,assembly=case['id'],building=case['building'],exact_physical_axis=None,component_date=None,restoration_state='type study, not surveyed present condition or certified original design',adopted_dimensions=case['evidence'],grade_counts=dict(Counter(e['grade'] for e in case['evidence'].values())),field_measurements_by_project=False,source_locator=case['pages']))
 out=dict(issue='12',status='external_dependency',source_sha256=fingerprints,cases=rows,new_axes_or_dates_invented=False,dimensions_changed=False,remaining=['axis-resolved measured drawings','component replacement and repair chronology','choose measured-state versus design reconstruction before substituting values'])
 (ROOT/'reports/issues/12.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS evidence provenance',len(rows),'cases')
if __name__=='__main__':main()
