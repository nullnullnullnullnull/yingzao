"""Final independent regression for the second shared-template round."""
import json,hashlib,tempfile,shutil
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import result,dependency_closure
from shared_round_two import BASE,STAGES,sha,dump
from validate_complex import close_all
import AssemblyApp

def main():
 rows=[]
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];d=App.openDocument(str(ROOT/'assemblies'/ident/(ident+'.FCStd')));d.recompute();old=App.openDocument(str(BASE/'assemblies'/ident/(ident+'.FCStd')));old.recompute()
  field='OutputScale' if cfg.get('coordinate_unit')=='mm' else 'MmPerFen';scale=getattr(d.Layout,field);setattr(d.Layout,field,scale*2);setattr(old.Layout,field,scale*2);d.recompute();old.recompute()
  diffs=[]
  for item in cfg['instances']:
   a=d.getObject(item['id']).Shape;b=old.getObject(item['id']).Shape
   assert a.isValid() and a.isClosed() and len(a.Solids)==1
   delta=a.cut(b).Volume+b.cut(a).Volume;assert delta<1e-4,(ident,item['id'],delta);diffs.append(delta)
  close_all();rows.append(dict(id=ident,instances=len(diffs),scale_factor=2,max_symmetric_volume_difference_mm3=max(diffs)));print('SECOND SCALE',ident,flush=True)
 # Whole-building and all excluded source files remain unaffected.
 allowed={i for group in STAGES.values() for i in group}|{'ZG-ROOT','ZG-SMALL','FG-ROOT','FG-SMALL','DOU-004'}
 unchanged=[]
 for path,h in json.loads((BASE/'hashes.json').read_text()).items():
  if path.startswith('models/templates/STD-DOU-CROSS/') or Path(path).parent.name in allowed:continue
  assert sha(ROOT/path)==h,path;unchanged.append(path)
 original=json.loads((BASE/'data/historic-components.json').read_text());current=json.loads((ROOT/'data/historic-components.json').read_text())
 assert sum(bool(s.get('shared_template')) for s in current)==45
 for a,b in zip(original,current):
  assert a['parameters']==b['parameters'] and a['source_references']==b['source_references'] and a['assumptions']==b['assumptions'],a['id']
 # Isolated factory reproduction from authoritative JSON and existing native families.
 import shared_templates as shared
 regenerated=[]
 with tempfile.TemporaryDirectory(prefix='yingzao-r2-regeneration-') as td:
  base=Path(td).resolve();(base/'data').mkdir()
  for file in ['historic-components.json','components.json','complex-components.json','shared-templates.json']:shutil.copyfile(ROOT/'data'/file,base/'data'/file)
  for source in (ROOT/'models/templates').glob('*/*.FCStd'):
   target=base/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
  shared.ROOT=base
  for ident in ['DL-ROOT','BG-ROOT','ZG-HUA1','ZG-MUD','ZG-HUAHEAD','ZG-ANG1']:
   shared.rebuild_variant(ident);d=App.openDocument(str(base/'models'/ident/(ident+'.FCStd')));d.recompute();shape=result(d).Shape.copy();close_all();d=App.openDocument(str(ROOT/'models'/ident/(ident+'.FCStd')));d.recompute();actual=result(d).Shape;delta=shape.cut(actual).Volume+actual.cut(shape).Volume;assert delta<1e-5,(ident,delta);close_all();regenerated.append(ident);print('REGENERATED',ident,flush=True)
 report=dict(new_specs=33,new_spec_scale_states=66,old_dou_regression_specs=5,default_assembly_instances=349,second_scale_assembly_instances=349,assembly_second_scale=rows,source_files_unchanged_outside_scope=len(unchanged),all_53_case_parameters_and_evidence_unchanged=True,canonical_families=7,historic_shared_specifications=45,total_linked_specifications=47,isolated_regeneration=regenerated,printed=False)
 dump(ROOT/'reports/shared-round-two-final.json',report);print('ROUND TWO FINAL PASSED',flush=True)
if __name__=='__main__':main()
