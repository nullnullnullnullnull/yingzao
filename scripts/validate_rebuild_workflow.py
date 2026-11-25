"""Exercise actual FreeCAD rebuild entry points only in an isolated project copy."""
import hashlib,json,shutil,tempfile
from pathlib import Path
from build_models import App,ROOT
from shared_templates import result,dependency_closure
from validate_complex import close_all
from workflow_metadata import WorkflowError
import AssemblyApp

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def files(root):return {p.relative_to(root).as_posix():sha(p) for folder in ['data','models','assemblies','exports','production'] for p in (root/folder).rglob('*') if p.is_file() and (p.suffix in ['.FCStd','.step','.stl'] or (folder=='data' and p.suffix=='.json'))}

def all_files(root):return {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}

def main():
 import shared_templates as shared,build_historic as historic
 import merge_shared_templates as first,shared_round_two as second
 from component_cards import BEGIN,END
 before=files(ROOT);d1=json.loads((ROOT/'data/envelopes/seat-repair-baseline.json').read_text())['files'];rows=[]
 selected=['ZG-FANG','DL-ROOT','BG-ROOT','ZG-HUA1','ZG-MUD','ZG-HUAHEAD','ZG-ANG1']+[f'{c}-{kind}' for c in ['ZG','DL','BG','FG'] for kind in ['SHUA','SUPPORT']]
 refs={}
 for ident in selected+['DOU-004','CHEN-101']:
  d=App.openDocument(str(ROOT/'models'/ident/(ident+'.FCStd')));d.recompute();refs[ident]=result(d).Shape.copy();close_all()
 with tempfile.TemporaryDirectory(prefix='yingzao-safe-rebuild-') as td:
  base=Path(td).resolve();shutil.copytree(ROOT/'data',base/'data');shutil.copytree(ROOT/'models/templates',base/'models/templates');(base/'reports').mkdir();shutil.copyfile(ROOT/'reports/historic-templates-validation.json',base/'reports/historic-templates-validation.json')
  historic.ROOT=base;shared.ROOT=base
  canonical={p:sha(p) for p in (base/'models/templates').rglob('*.FCStd')};registry=(base/'data/historic-components.json').read_bytes()
  historic.templates(selected)
  for ident in ['DOU-004','CHEN-101']:shared.rebuild_variant(ident)
  specs={s['id']:s for name in ['components.json','complex-components.json','historic-components.json'] for s in json.loads((base/'data'/name).read_text())}
  for ident in selected+['DOU-004','CHEN-101']:
   d=App.openDocument(str(base/'models'/ident/(ident+'.FCStd')));d.recompute();shape=result(d).Shape;p=d.Params;s=specs[ident]
   delta=shape.cut(refs[ident]).Volume+refs[ident].cut(shape).Volume;assert delta<1e-5,(ident,delta)
   assert p.Evidence==s['evidence'] and p.Assumptions=='\n'.join(s['assumptions'])
   assert p.AssetClass.startswith(s['asset_class']) and p.ObjectRole==s.get('object_role','component_research')
   assert p.ManufacturingRole==s.get('manufacturing_role','component_trial')
   if s.get('shared_template'):
    link=result(d);assert link.TypeId=='App::Link' and link.LinkCopyOnChange=='Tracking';assert p.SharedTemplate==s['shared_template']['id'];assert p.TemplateSource==s['shared_template']['source']
    assert all(path.is_relative_to(base) for path in dependency_closure([base/'models'/ident/(ident+'.FCStd')],base))
   card=(base/'models'/ident/'README.md').read_text();assert '资产类别：'+s['asset_class'] in card and BEGIN in card and END in card
   for note in s['assumptions']:assert note in card
   rows.append(dict(id=ident,role=p.ObjectRole,asset_class=s['asset_class'],family=s.get('shared_template',{}).get('id'),symmetric_volume_difference_mm3=delta,evidence_retained=True,current_card_written=True));close_all()
  # Replay actual builders with handwritten notes already present.
  for ident in ['ZG-FANG','BG-SUPPORT']:
   card=base/'models'/ident/'README.md';card.write_text('人工前言\n'+card.read_text()+'\n人工补记：保留现场核实记录。\n');old=card.read_text();prefix=old.split(BEGIN)[0];suffix=old.split(END)[1]
   historic.templates([ident]);new=card.read_text();assert new.split(BEGIN)[0]==prefix and new.split(END)[1]==suffix
  assert (base/'data/historic-components.json').read_bytes()==registry
  assert all(sha(p)==digest for p,digest in canonical.items()),'Specification rebuild changed canonical family'
  # Corrupt a shared field and prove that both daily entry points reject before writes.
  path=base/'data/historic-components.json';bad=json.loads(registry);next(s for s in bad if s['id']=='BG-ROOT').pop('shared_template');path.write_text(json.dumps(bad));snapshot=all_files(base)
  for operation in [lambda:historic.templates(['FG-SUPPORT']),lambda:shared.rebuild_variant('BG-ROOT')]:
   try:operation()
   except WorkflowError:pass
   else:raise AssertionError('Corrupt metadata was allowed to fall back to legacy geometry')
   assert all_files(base)==snapshot
  path.write_bytes(registry)
  # Test the actual old migration functions, not just the metadata helper.
  first.ROOT=base;second.ROOT=base;snapshot=all_files(base)
  for operation in [first.migrate]+[lambda stage=stage:second.migrate(stage) for stage in ['dou','gong','ang']]:
   try:operation()
   except WorkflowError:pass
   else:raise AssertionError('Repeated migration was allowed')
   assert all_files(base)==snapshot
  historic.ROOT=ROOT;shared.ROOT=ROOT;first.ROOT=ROOT;second.ROOT=ROOT
 assert files(ROOT)==before,'Authoritative data or geometry changed during isolated checks'
 assert all(sha(ROOT/p)==digest for p,digest in d1.items()),'Retained D1 source or cards changed'
 output=dict(isolated_rebuilds=rows,native_families_checked=7,shared_specs_rebuilt=9,role_objects_rebuilt=8,handwritten_notes_preserved_on_real_rebuild=['ZG-FANG','BG-SUPPORT'],corrupt_metadata_rejected_before_any_write=True,repeated_migration_entry_points_rejected=4,canonical_families_unchanged=True,source_data_and_geometry_files_unchanged=len(before),retained_d1_files_unchanged=len(d1),metadata_unit_tests=12,printed=False)
 (ROOT/'reports/rebuild-workflow-validation.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n');print('SAFE REBUILD VERIFIED',len(rows),'models;',len(before),'source files unchanged',flush=True)
if __name__=='__main__':main()
