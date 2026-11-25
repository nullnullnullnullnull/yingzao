import json
from build_models import App,ROOT
from continuous_paths import search_pair
from validate_complex import close_all
import AssemblyApp

def main():
 from issue_evidence import production_inputs
 rows=[];fingerprints=production_inputs([f'ASM-{n:03}' for n in range(1,10)])
 for n in range(1,10):
  ident=f'ASM-{n:03}';report=json.loads((ROOT/'reports/production'/f'{ident}.json').read_text());pending=[p for p in report['pairwise_insertion_checks'] if p['status'].startswith('pending')]
  if not pending:continue
  d=App.openDocument(str(ROOT/'production'/ident/f'{ident}-gap020.FCStd'));d.recompute()
  for p in pending:
   r=search_pair(d.getObject(p['male']).Shape,d.getObject(p['female']).Shape);rows.append(dict(assembly=ident,male=p['male'],female=p['female'],**r));print('PATH',ident,p['male'],p['female'],r['status'],flush=True)
  close_all()
 out=dict(issue='07',source_sha256=fingerprints,method='full boundary-face translational sweeps',volume_tolerance_mm3=1e-5,pairs=rows,verified=sum(not r['status'].startswith('pending') for r in rows),remaining=sum(r['status'].startswith('pending') for r in rows),global_assembly_order_proven=False,rotations_tested=False)
 (ROOT/'reports/issues/07.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
