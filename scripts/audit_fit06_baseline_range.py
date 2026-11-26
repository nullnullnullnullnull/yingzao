"""Read-only audit of newly tested combinations in the original production CAD."""
import json,shutil
from build_models import App,Part,ROOT
from fit06_workspace import STATES,registry,shape_info,prepare,sha
from validate_complex import close_all
import AssemblyApp

def main():
 rows=[]
 for ident in ['ASM-008','ASM-009']:
  reg=registry(ident,original=True);base=prepare(ROOT/'tmp/fit06-original-range'/ident);backup=ROOT/f'tmp/fit06-prepromotion/{ident}/production';assert backup.exists(),'Original production backup required';shutil.copytree(backup,base/'production'/ident,dirs_exist_ok=True);f=base/f'production/{ident}/{ident}-production.FCStd';locked=json.loads((ROOT/'reports/issues/06-repair/baseline.json').read_text());assert sha(f)==locked[f'production/{ident}/{ident}-production.FCStd'];d=App.openDocument(str(f));d.recompute();cases=[]
  for gap,scale in STATES:
   d.PrintProfile.FitClearanceMm=gap;d.PrintProfile.OutputScaleFactor=scale;d.recompute();bad=[]
   for i in reg['instances']:
    sh=d.getObject(i['id']).Shape
    if sh.isNull() or not sh.isValid() or len(sh.Solids)!=1:bad.append(dict(instance=i['id'],shape=shape_info(sh)))
   distance=[]
   for r in reg['contacts']:
    if not r['male']:continue
    s=d.getObject(r['male']).Shape
    if s.isNull():continue
    value=s.distToShape(Part.Vertex(App.Vector(*r['sample'])*scale))[0];target=gap*r['clearance_fraction']
    if value<target-1e-4:distance.append(dict(interface=r['id'],owner=r['male'],actual=value,target=target))
   cases.append(dict(gap=gap,scale=scale,invalid_or_multisolid=bad,clearance_failures=distance));print('OLD BASELINE',ident,gap,scale,'bad',[(r['instance'],len(r['shape']['solids'])) for r in bad],distance,flush=True)
  rows.append(dict(assembly=ident,cases=cases,production_modified=False));close_all()
 (ROOT/'reports/issues/06-repair/baseline-expanded-range.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
