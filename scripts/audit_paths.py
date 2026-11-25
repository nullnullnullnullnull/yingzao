import argparse,json
from build_models import App,ROOT
from continuous_paths import search_pair
from validate_complex import close_all
import AssemblyApp

def main():
 from issue_evidence import production_inputs
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='+');args=p.parse_args();selected=set(args.only or [f'ASM-{n:03}' for n in range(1,10)]);rows=[];fingerprints=production_inputs([f'ASM-{n:03}' for n in range(1,10)])
 if args.only:
  old=json.loads((ROOT/'reports/issues/07.json').read_text());allowed=[f'production/{i}/' for i in selected]+[f'data/production/interfaces/{i}.json' for i in selected]
  changed=[p for p,h in old['source_sha256'].items() if fingerprints.get(p)!=h]
  assert all(any(p.startswith(prefix) for prefix in allowed) for p in changed),'Unselected audit inputs changed'
  rows=[r for r in old['pairs'] if r['assembly'] not in selected]
 for n in range(1,10):
  ident=f'ASM-{n:03}'
  if ident not in selected:continue
  report=json.loads((ROOT/'reports/production'/f'{ident}.json').read_text());pending=[p for p in report['pairwise_insertion_checks'] if p['status'].startswith('pending')]
  if not pending:continue
  d=App.openDocument(str(ROOT/'production'/ident/f'{ident}-gap020.FCStd'));d.recompute()
  for p in pending:
   r=search_pair(d.getObject(p['male']).Shape,d.getObject(p['female']).Shape);rows.append(dict(assembly=ident,male=p['male'],female=p['female'],**r));print('PATH',ident,p['male'],p['female'],r['status'],flush=True)
  close_all()
 assert fingerprints==production_inputs([f'ASM-{n:03}' for n in range(1,10)]),'Audit inputs changed during verification'
 out=dict(issue='07',incremental_rechecked_assemblies=sorted(selected),unchanged_inputs_verified=True,source_sha256=fingerprints,status='partial',pending_interpretation='No tested translation proved; not impossibility. Ordered machining pairs may include opposite directions for the same physical joint.',method='full boundary-face translational sweeps',volume_tolerance_mm3=1e-5,pairs=rows,verified=sum(not r['status'].startswith('pending') for r in rows),remaining=sum(r['status'].startswith('pending') for r in rows),global_assembly_order_proven=False,rotations_tested=False)
 (ROOT/'reports/issues/07.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
