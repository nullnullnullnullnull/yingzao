"""Private native workspaces for the eleven pending mating regions."""
import json,shutil,hashlib
from pathlib import Path
from build_models import App,ROOT
from validate_complex import close_all
import AssemblyApp
TARGETS={'ASM-006':'HuaHead','ASM-008':'Ang1','ASM-009':'Ang1'}
STATES=[(gap,scale) for scale in [.5,1,2] for gap in [0,.1,.2,.3]]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def registry(ident,original=False):return json.loads((ROOT/f'reports/issues/06-repair/registries/{ident}.json' if original else ROOT/f'data/production/interfaces/{ident}.json').read_text())
def contacts(ident):
 key=TARGETS[ident]
 return [dict(r,male=r.get('candidate_male',r['male']),female=r.get('candidate_female',r['female'])) for r in registry(ident,original=True)['contacts'] if r.get('candidate_male',r['male'])==key]
def prepare(base):
 base=Path(base).resolve();base.mkdir(parents=True,exist_ok=True)
 for relative in json.loads((ROOT/'data/production/research-lock.json').read_text()):
  p=base/relative;p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists():shutil.copyfile(ROOT/relative,p)
 return base

def document(base,ident,name='diagnostic'):
 reg=registry(ident);key=TARGETS[ident];folder=base/'production'/ident;folder.mkdir(parents=True,exist_ok=True)
 source=App.openDocument(str(base/'assemblies'/ident/(ident+'.FCStd')));source.recompute();d=App.newDocument(ident.replace('-','_')+'_'+name);d.saveAs(str(folder/(name+'.FCStd')))
 p=d.addObject('App::FeaturePython','PrintProfile')
 for k,v in dict(FitClearanceMm=0.,OutputScaleFactor=1.,EdgeReliefFactor=.5,ToolOutwardMm=.01).items():p.addProperty('App::PropertyFloat',k);setattr(p,k,v)
 group=d.addObject('App::DocumentObjectGroup','Compensation');refs={}
 for item in reg['instances']:
  k=item['id'];o=d.addObject('App::Link','Nominal_'+k);o.setLink(source.getObject(k));o.LinkTransform=True;o.setExpression('Scale','PrintProfile.OutputScaleFactor');group.addObject(o);refs[k]=o
 d.recompute();return d,group,refs

def shape_info(s):
 if s.isNull():return dict(null=True,valid=False,solids=[])
 return dict(null=False,valid=s.isValid(),volume_mm3=s.Volume,solids=[dict(volume_mm3=x.Volume,bounds=[getattr(x.BoundBox,k) for k in ['XMin','YMin','ZMin','XMax','YMax','ZMax']]) for x in s.Solids])
def baseline():
 files=set(json.loads((ROOT/'data/production/research-lock.json').read_text()))
 for ident in [f'ASM-{i:03}' for i in range(1,10)]:
  files.update(p.relative_to(ROOT).as_posix() for p in (ROOT/'production'/ident).rglob('*') if p.is_file() and p.suffix in ['.FCStd','.step','.stl','.json'])
 files.update(p.relative_to(ROOT).as_posix() for p in (ROOT/'data').rglob('*.json'))
 return {p:sha(ROOT/p) for p in sorted(files)}
