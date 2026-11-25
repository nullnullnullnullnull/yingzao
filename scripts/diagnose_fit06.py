"""Reproduce pending-region failures without editing maintained CAD or registries."""
import json
from build_models import ROOT,App
from fit06_workspace import TARGETS,prepare,document,contacts,shape_info,baseline
from validate_complex import close_all
from build_production import apply_compensation

def main():
 original=baseline();base=prepare(ROOT/'tmp/fit06-diagnosis');rows=[]
 for ident,key in TARGETS.items():
  d,g,refs=document(base,ident);regions=contacts(ident);finals={k:v for k,v in refs.items()};failure=None
  try:
   apply_compensation(d,g,refs,finals,regions)
   if ident=='ASM-008':
    # Recreate the frozen old single-input merge, not the repaired factory.
    old=d.addObject('Part::MultiFuse','CombinedTools_Ang1');old.Shapes=[d.getObject('Fit_Ang1').Tool];old.Refine=True;g.addObject(old);d.getObject('Fit_Ang1').Tool=old;d.recompute();failure='legacy single-input MultiFuse'
  except Exception as e:failure=str(e)
  states=[]
  for gap,scale in [(0,1),(.2,1),(.2,.5),(.3,1)]:
   d.PrintProfile.FitClearanceMm=gap;d.PrintProfile.OutputScaleFactor=scale;d.recompute();feature=d.getObject('Fit_'+key);measurements=[]
   for r in regions:
    if feature and not feature.Shape.isNull():measurements.append(dict(interface=r['id'],target_mm=gap*r['clearance_fraction'],nearest_mm=feature.Shape.distToShape(__import__('Part').Vertex(App.Vector(*r['sample'])*scale))[0]))
   bad=[]
   for o in d.Objects:
    if 'Shape' in o.PropertiesList and (o.Name.startswith(('Contact_','PatchFaces_','EdgeRelief_','GapTool_','CombinedTools_','Fit_'))):
     s=o.Shape
     if s.isNull() or not s.isValid() or 'Invalid' in o.State or 'Error' in o.State:bad.append(dict(feature=o.Name,type=o.TypeId,state=list(o.State),shape=shape_info(s)))
   states.append(dict(gap=gap,scale=scale,result=shape_info(feature.Shape) if feature else None,first_invalid=bad[0] if bad else None,invalid_features=bad,measurements=measurements))
  critical=(.2,.5) if ident=='ASM-006' else (0,1) if ident=='ASM-008' else (.3,1)
  d.PrintProfile.FitClearanceMm,d.PrintProfile.OutputScaleFactor=critical;d.recompute()
  selected=next(r for r in regions if r['id']==('J0075' if ident=='ASM-009' else regions[0]['id']));point=App.Vector(*selected['sample'])*critical[1]
  plane=d.addObject('Part::Plane','DiagnosticPlane');plane.Length=1000;plane.Width=1000;plane.Placement=App.Placement(App.Vector(point.x,-500,500),App.Rotation(App.Vector(0,1,0),90))
  import matplotlib;matplotlib.use('Agg')
  import matplotlib.pyplot as plt
  fig,ax=plt.subplots(figsize=(6,5))
  for label,obj,color in [('nominal',refs[key],'#94714e'),('failed compensation',d.getObject('Fit_'+key),'#c34d3c')]:
   if not obj or obj.Shape.isNull():continue
   section=d.addObject('Part::Section','Section_'+label.replace(' ','_'));section.Base=obj;section.Tool=plane;d.recompute()
   for ni,edge in enumerate(section.Shape.Edges):
    pts=edge.discretize(Number=30);ax.plot([p.y for p in pts],[p.z for p in pts],color=color,label=label if ni==0 else None,linewidth=1.4)
  ax.set_aspect('equal');ax.set_xlabel('Y / final mm');ax.set_ylabel('Z / final mm');ax.set_title(ident+' / '+key+' native X section');ax.legend();fig.tight_layout();fig.savefig(ROOT/'reports/issues/06-repair'/(ident+'-section.png'),dpi=140);plt.close(fig)
  d.save();rows.append(dict(assembly=ident,instance=key,construction_error=failure,regions=regions,states=states,diagnostic_cad=(base/'production'/ident/'diagnostic.FCStd').relative_to(ROOT).as_posix()));close_all();print('DIAGNOSED',ident,flush=True)
 assert len(rows[0]['states'][2]['result']['solids'])==2
 assert rows[1]['states'][0]['first_invalid']['feature']=='CombinedTools_Ang1'
 failed=next(r for r in rows[2]['states'][3]['measurements'] if r['interface']=='J0075');assert failed['nearest_mm']<failed['target_mm']-1e-4
 assert baseline()==original,'Maintained assets changed during diagnosis'
 folder=ROOT/'reports/issues/06-repair';
 if not (folder/'baseline.json').exists():(folder/'baseline.json').write_text(json.dumps(original,ensure_ascii=False,indent=2)+'\n')
 (folder/'diagnosis.json').write_text(json.dumps(dict(nodes=rows,maintained_assets_unchanged=True),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
