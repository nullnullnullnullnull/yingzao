"""Isolated experiments; no maintained production assets are promoted here."""
import argparse,json,copy
from build_models import App,Part,ROOT
from fit06_workspace import prepare,document,contacts,TARGETS,STATES,shape_info,registry
from validate_complex import close_all

def rect_tool(d,g,refs,r,through=False,relief=.5):
 a=refs[r['male']].Shape.Faces[r['male_face']-1];b=refs[r['female']].Shape.Faces[r['female_face']-1];patch=a.common(b);bb=patch.BoundBox
 assert abs(r['normal'][1])>.99999
 o=d.addObject('Part::Box','RectTool_'+r['id']);g.addObject(o);n=r['normal'][1];y=(bb.YMin+bb.YMax)/2
 for prop,expr in dict(Length=f'{bb.XLength}*PrintProfile.OutputScaleFactor+2*PrintProfile.FitClearanceMm*{relief}',Height=f'{bb.ZLength}*PrintProfile.OutputScaleFactor+2*PrintProfile.FitClearanceMm*{relief}',Width=f'PrintProfile.FitClearanceMm*{r["clearance_fraction"]}+PrintProfile.ToolOutwardMm',**{'Placement.Base.x':f'{bb.XMin}*PrintProfile.OutputScaleFactor-PrintProfile.FitClearanceMm*{relief}','Placement.Base.z':f'{bb.ZMin}*PrintProfile.OutputScaleFactor-PrintProfile.FitClearanceMm*{relief}','Placement.Base.y':f'{y}*PrintProfile.OutputScaleFactor'+(f'-PrintProfile.FitClearanceMm*{r["clearance_fraction"]}' if n>0 else '-PrintProfile.ToolOutwardMm')}).items():o.setExpression(prop,expr)
 if through:
  out=refs[r['male']].Shape.BoundBox.YLength+1
  o.setExpression('Width',f'PrintProfile.FitClearanceMm*{r["clearance_fraction"]}+PrintProfile.ToolOutwardMm+{out}*PrintProfile.OutputScaleFactor*(PrintProfile.FitClearanceMm==0 ? 0 : 1)')
  if n<0:o.setExpression('Placement.Base.y',f'{y}*PrintProfile.OutputScaleFactor-PrintProfile.ToolOutwardMm-{out}*PrintProfile.OutputScaleFactor*(PrintProfile.FitClearanceMm==0 ? 0 : 1)')
 o.setExpression('Placement.Base.y',f'PrintProfile.FitClearanceMm==0 ? {refs[r["male"]].Shape.BoundBox.YMax+100}*PrintProfile.OutputScaleFactor : ('+dict(o.ExpressionEngine)['Placement.Base.y']+')')
 d.recompute();return o

def main():
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='+',default=list(TARGETS));p.add_argument('--method',choices=['rect','through','swap87','swap86-87','affine87','affine86-87','mixed87','mixed86-87','rounded87','rounded-all87'],default='rect');a=p.parse_args();rows=[];base=prepare(ROOT/'tmp/fit06-trial')
 for ident in a.only:
  key=TARGETS[ident];d,g,refs=document(base,ident,a.method.replace('-','_'));rs=contacts(ident);tools={}
  if a.method.startswith(('swap','affine','mixed','rounded')):
   for r in rs:
    if r['id'] in (['J0087'] if a.method in ['swap87','affine87','mixed87','rounded87','rounded-all87'] else ['J0086','J0087']):
     r['male'],r['female']=r['female'],r['male'];r['male_face'],r['female_face']=r['female_face'],r['male_face'];r['normal']=[-v for v in r['normal']]
  if a.method.startswith('mixed'):
   for r in rs:
    if r['id'] in ['J0086','J0087']:r['compensation_method']='local_box'
  if a.method.startswith('rounded'):
   for r in rs:
    if a.method=='rounded-all87' or r['id'] in ['J0086','J0087']:r['compensation_method']='rounded_patch'
  if a.method.startswith(('affine','mixed','rounded')):
   from build_production import apply_compensation
   finals=dict(refs);ops=apply_compensation(d,g,refs,finals,rs);finals={k:finals[k] for k in {r['male'] for r in rs}}
  else:
   for r in rs:tools.setdefault(r['male'],[]).append(rect_tool(d,g,refs,r,a.method=='through'))
   finals={}
   for k,ts in tools.items():
    if len(ts)>1:
     union=d.addObject('Part::MultiFuse','Combined_'+k);union.Shapes=ts;union.Refine=True;g.addObject(union);d.recompute()
    else:union=ts[0]
    cut=d.addObject('Part::Cut','Fit_'+k);cut.Base=refs[k];cut.Tool=union;cut.Refine=True;g.addObject(cut);d.recompute();finals[k]=cut
  cases=[]
  for gap,scale in STATES:
   d.PrintProfile.FitClearanceMm=gap;d.PrintProfile.OutputScaleFactor=scale;d.recompute();bad=[dict(feature=o.Name,state=list(o.State)) for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State];measured=[];lost=[]
   for k,f in finals.items():
    info=shape_info(f.Shape)
    if not info['valid'] or len(info['solids'])!=1:bad.append(dict(part=k,**info));continue
    old=refs[k].Shape
    if gap==0 and old.cut(f.Shape).Volume>1e-5:bad.append(dict(part=k,zero_delta=old.cut(f.Shape).Volume))
    for r in registry(ident)['contacts']:
     if r['status'].startswith('protected') and k in [r['a'],r['b']]:
      before=refs[r['a']].Shape.Faces[r['face_a']-1].common(refs[r['b']].Shape.Faces[r['face_b']-1]);missing=before.cut(f.Shape);area=0 if missing.isNull() else missing.Area
      if area>1e-5:lost.append(dict(part=k,interface=r['id'],status=r['status'],old_area=before.Area,lost_area=area))
   for r in rs:
    sh=finals[r['male']].Shape
    if sh.isNull():continue
    actual=sh.distToShape(Part.Vertex(App.Vector(*r['sample'])*scale))[0];target=gap*r['clearance_fraction'];measured.append(dict(interface=r['id'],actual=actual,target=target))
    if actual<target-1e-4:bad.append(dict(interface=r['id'],actual=actual,target=target))
   cases.append(dict(gap=gap,scale=scale,errors=bad,measurements=measured,lost_footprints=lost));print('TRIAL',ident,a.method,gap,scale,'errors',len(bad),'lost',len(lost),flush=True)
  d.save();rows.append(dict(assembly=ident,method=a.method,cases=cases,all_numeric_pass=all(not c['errors'] for c in cases)));close_all()
 (ROOT/'reports/issues/06-repair'/('trial-'+a.method+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
