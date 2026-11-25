"""Before/after finite wall samples for repaired production instances only."""
import argparse,json,shutil
from build_models import App,ROOT
from fit06_workspace import prepare
from validate_complex import close_all
from screen_print_features import samples
import AssemblyApp

def main():
 p=argparse.ArgumentParser();p.add_argument('--assembly',required=True);a=p.parse_args();ident=a.assembly
 receipt=json.loads((ROOT/f'reports/issues/06-repair/{ident}-validation.json').read_text());reg=json.loads((ROOT/f'data/production/interfaces/{ident}.json').read_text());changed=sorted({r['male'] for r in reg['contacts'] if r['id'] in receipt.get('verified_interfaces',receipt['recovered_interfaces'])});beforebase=prepare(ROOT/'tmp/fit06-screen-before'/ident)
 backup=ROOT/f'tmp/fit06-prepromotion/{ident}/production'
 assert backup.exists(),'Pre-promotion CAD required for before/after screening'
 target=beforebase/'production'/ident;shutil.copytree(backup,target,dirs_exist_ok=True);rows=[]
 for label,base in [('before',beforebase),('after',ROOT)]:
  d=App.openDocument(str(base/f'production/{ident}/{ident}-gap020.FCStd'));d.recompute();assert abs(d.PrintProfile.FitClearanceMm-.2)<1e-9 and abs(d.PrintProfile.OutputScaleFactor-1)<1e-9
  for k in changed:rows.append(dict(version=label,instance=k,**samples(d.getObject(k).Shape,24)))
  close_all()
 out=dict(assembly=ident,profile='gap020',OutputScaleFactor=1,rows=rows,global_minimum_proven=False,coverage_changes_with_topology=True,physical_printing_verified=False,note='Finite samples; changed face inventories prevent declaring a warning eliminated merely because a sampled minimum increases')
 (ROOT/f'reports/issues/06-repair/{ident}-features.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('SCREENED',ident,[(r['version'],r['instance'],r['minimum_sampled_span_mm']) for r in rows])
if __name__=='__main__':main()
