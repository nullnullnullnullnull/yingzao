"""Export a named manufacturing trial without rebuilding or changing research CAD.
Run with FreeCAD Python. Profile values are final millimetres, never fen.
"""
import argparse,json,re,shutil,tempfile
from pathlib import Path
from build_models import App,Part,ROOT,render
from build_doukou import export_step
from build_production import rebind_nominal
from register_production import assert_research_unchanged,dump,sha
from validate_production import open_saved,inspect_case
from production_context import context,seal,validate_profile
from validate_complex import close_all
import AssemblyApp,MeshPart

def main():
 p=argparse.ArgumentParser();p.add_argument('--assembly',required=True);p.add_argument('--profile',default='gap020');p.add_argument('--gap',type=float);p.add_argument('--scale',type=float);p.add_argument('--name');a=p.parse_args()
 assert re.fullmatch(r'ASM-00[1-9]',a.assembly),'unknown assembly'
 profiles=json.loads((ROOT/'data/production/profiles.json').read_text())['profiles'];preset=next((p for p in profiles if p['id']==a.profile),None);assert preset,'Unknown profile; add it to data/production/profiles.json first'
 gap=a.gap if a.gap is not None else preset['FitClearanceMm'];factor=a.scale if a.scale is not None else preset['OutputScaleFactor']
 from parameter_rules import production_parameters
 production_parameters(gap,factor,preset.get('BlindDepthAllowanceMm',0))
 assert preset.get('BlindDepthAllowanceMm',0)==0,'No blind interface registered for these assemblies; use PIN coupon or explicitly register the joint first'
 name=a.name or a.profile+'-custom';assert name not in ['gap020','research'],'reserved catalogue identifier; choose a custom name';assert re.fullmatch('[A-Za-z0-9_-]{1,50}',name),'output name must be a short ASCII identifier'
 assert_research_unchanged();reg=json.loads((ROOT/'data/production/interfaces'/f'{a.assembly}.json').read_text())
 for file,h in reg['source_files'].items():assert sha(ROOT/file)==h,('research version changed; re-register first',file)
 current=context(a.assembly)
 folder=ROOT/'production'/a.assembly/'profiles'/name
 parent=folder.parent;parent.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='.'+name+'-',dir=parent))
 try:
  d,objects=open_saved(ROOT/'production'/a.assembly/f'{a.assembly}-production.FCStd',reg)
  assert d.PrintProfile.InterfaceRegistrySHA256==current['registry_sha256'],'Production CAD registry stamp is stale'
  folder=stage
  case=inspect_case(d,objects,reg,gap,factor)
  from regional_fit_checks import validate as validate_regions
  regional=validate_regions(d,objects,reg,gap,factor)
  if regional:case['regional_checks']=regional
  d.saveAs(str(folder/f'{a.assembly}-{name}.FCStd'));source=App.openDocument(str(ROOT/'assemblies'/a.assembly/f'{a.assembly}.FCStd'));rebind_nominal(d,source,reg);d.save();compound=Part.makeCompound([o.Shape for o in objects.values()]);export_step(compound,folder/f'{a.assembly}.step');(folder/'parts').mkdir(exist_ok=True)
  for k,o in objects.items():
   mesh=MeshPart.meshFromShape(Shape=o.Shape,LinearDeflection=.04,AngularDeflection=.15,Relative=False);assert mesh.isSolid();mesh.write(str(folder/'parts'/f'{k}.stl'))
  render(compound,folder/'views.png',a.assembly+' | '+name+' | clearance '+str(gap)+' mm')
  dump(folder/'profile.json',dict(id=name,assembly=a.assembly,FitClearanceMm=gap,BlindDepthAllowanceMm=0,OutputScaleFactor=factor,validation=case,calibrated=False,source_files=reg['source_files'],**seal(folder,a.assembly),note='Must still check material, build orientation, wall strength, global assembly order and physical fit.'))
  close_all();validate_profile(a.assembly,stage);assert_research_unchanged()
  target=parent/name;backup=parent/('.'+name+'-previous')
  assert not backup.exists(),'Unexpected previous transaction; inspect before proceeding'
  if target.exists():target.rename(backup)
  try:stage.rename(target)
  except Exception:
   if backup.exists():backup.rename(target)
   raise
  if backup.exists():shutil.rmtree(backup)
  print('EXPORTED',a.assembly,name,'gap',gap,'scale',factor)
 finally:
  close_all()
  if stage.exists():shutil.rmtree(stage)

if __name__=='__main__':main()
