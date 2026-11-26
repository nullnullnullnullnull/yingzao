"""Reopen every catalogue source and canonical family, compare saved exports."""
import json,hashlib
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import result,dependency_closure
from validate_complex import close_all
from register_production import assert_research_unchanged
import AssemblyApp,Mesh

def main():
 catalog=json.loads((ROOT/'web/generated/catalog.json').read_text());rows=[]
 for p in catalog['parts']:
  ident=p['id'];cad=ROOT/'models'/ident/(ident+'.FCStd');deps=dependency_closure([cad]);d=App.openDocument(str(cad));d.recompute();s=result(d).Shape
  assert not [(o.Name,o.State) for o in d.Objects if 'Error' in o.State or 'Invalid' in o.State],ident
  assert s.isValid() and s.Solids and all(x.isClosed() and x.Volume>0 for x in s.Solids),ident
  step=Part.read(str(ROOT/'exports'/ident/(ident+'.step')));assert step.isValid() and len(step.Solids)==len(s.Solids) and abs(step.Volume-s.Volume)<max(.001,s.Volume*1e-8),(ident,'STEP/source')
  mesh=Mesh.Mesh(str(ROOT/'exports'/ident/(ident+'.stl')));assert mesh.isSolid() and not mesh.hasNonManifolds(),ident
  rows.append(dict(part=ident,solids=len(s.Solids),source_sha256=hashlib.sha256(cad.read_bytes()).hexdigest(),native_dependencies=len(deps),step_matches=True,stl_closed=True));close_all();print('ASSET',ident,flush=True)
 families=[]
 for cad in sorted((ROOT/'models/templates').glob('*/*.FCStd')):
  d=App.openDocument(str(cad));d.recompute();s=result(d).Shape;assert s.isValid() and len(s.Solids)==1 and s.isClosed();families.append(cad.parent.name);close_all()
 out=dict(parts=rows,canonical_families=families,research_lock_files=assert_research_unchanged(),physical_printing_verified=False)
 (ROOT/'reports/all-assets-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS',len(rows),'sources and',len(families),'canonical families')
if __name__=='__main__':main()
