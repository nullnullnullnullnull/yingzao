"""Native inward-normal wall samples, with explicit finite-sampling limitations."""
import argparse,json,math
from build_models import App,Part,ROOT
from validate_complex import close_all
import AssemblyApp

def samples(shape,limit=48):
 span=max(shape.BoundBox.XLength,shape.BoundBox.YLength,shape.BoundBox.ZLength)*2+1;results=[];covered=0;uncertain=0
 faces=sorted(shape.Faces,key=lambda f:f.Area,reverse=True)
 for face in faces:
  if len(results)>=limit:break
  verts,tris=face.tessellate(.08)
  if not tris:continue
  tri=max(tris,key=lambda t:(verts[t[1]]-verts[t[0]]).cross(verts[t[2]]-verts[t[0]]).Length)
  centroid=sum((verts[i] for i in tri),App.Vector())/3
  try:
   u,v=face.Surface.parameter(centroid);point=face.valueAt(u,v);normal=face.normalAt(u,v);start=point-normal*.00001
   if not shape.isInside(start,1e-6,False):uncertain+=1;continue
   line=Part.makeLine(start,point-normal*span);cut=line.common(shape)
   if cut.isNull():uncertain+=1;continue
   edges=[e for e in cut.Edges if min((vert.Point-start).Length for vert in e.Vertexes)<.001]
   if not edges:uncertain+=1;continue
   width=min(e.Length for e in edges)+.00001
   if width>1e-5:results.append(dict(point=list(point),normal=list(normal),material_span_mm=width));covered+=1
  except Exception:uncertain+=1
 return dict(minimum_sampled_span_mm=min((r['material_span_mm'] for r in results),default=None),samples=results,covered_faces=covered,total_faces=len(faces),unresolved_faces=uncertain+max(0,len(faces)-covered-uncertain),global_minimum_proven=False)

def main():
 from issue_evidence import production_inputs
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='+');p.add_argument('--limit',type=int,default=48);a=p.parse_args();rows=[]
 for n in range(1,10):
  ident=f'ASM-{n:03}'
  if a.only and ident not in a.only:continue
  reg=json.loads((ROOT/'production'/ident/'interfaces.json').read_text());d=App.openDocument(str(ROOT/'production'/ident/f'{ident}-gap020.FCStd'));d.recompute()
  for i in reg['instances']:
   r=samples(d.getObject(i['id']).Shape,a.limit);value=r['minimum_sampled_span_mm'];level='not_evaluated' if value is None else 'thin_sample_below_two_nominal_nozzle_diameters' if value<.8 else 'review_sample_below_three_nominal_nozzle_diameters' if value<1.2 else 'no_thin_sample_detected'
   rows.append(dict(assembly=ident,instance=i['id'],part=i['part'],screening=level,**r));print('FEATURE',ident,i['id'],value,flush=True)
  close_all()
 (ROOT/'reports/issues/08.json').write_text(json.dumps(dict(issue='08',source_sha256=production_inputs(sorted({r['assembly'] for r in rows})),status='partial',technology='FDM provisional 0.4mm nozzle / 0.2mm layer',thresholds=dict(critical_screen_mm=.8,review_screen_mm=1.2,basis='two/three nominal nozzle diameters; heuristic, not slicer extrusion width or strength certification'),instances=rows,global_minimum_proven=False,orientation_and_slicing_pending=True),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
