"""Record native part envelopes; no printer volume/orientation is assumed."""
import json
from build_models import App,ROOT
from validate_complex import close_all
from issue_evidence import production_inputs
import AssemblyApp

def main():
 rows=[];ids=[f'ASM-{i:03}' for i in range(1,10)]
 for ident in ids:
  reg=json.loads((ROOT/f'data/production/interfaces/{ident}.json').read_text());d=App.openDocument(str(ROOT/f'production/{ident}/{ident}-gap020.FCStd'));d.recompute()
  for i in reg['instances']:
   b=d.getObject(i['id']).Shape.optimalBoundingBox(False);dims=[b.XLength,b.YLength,b.ZLength];rows.append(dict(assembly=ident,instance=i['id'],part=i['part'],assembly_axes_envelope_mm=dims,longest_axis_mm=max(dims),fits_device=None))
  close_all()
 rows.sort(key=lambda r:r['longest_axis_mm'],reverse=True)
 out=dict(profile='gap020',OutputScaleFactor=1,source_sha256=production_inputs(ids),parts=rows,build_volume_mm=None,orientation_optimized=False,device_fit_verified=False,note='Axis-aligned native envelope, not a minimum packing box or device-fit result')
 (ROOT/'reports/print-envelope-screening.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PRINT ENVELOPES',len(rows),'largest axis',rows[0]['longest_axis_mm'],rows[0]['assembly'],rows[0]['instance'])
if __name__=='__main__':main()
