"""Reopen the actual catalogue ZIPs, with every CAD dependency inside extraction."""
import json,tempfile,zipfile
from pathlib import Path
from build_models import App,ROOT
from shared_templates import result,VARIANTS,dependency_closure
from validate_complex import close_all
from validate_production import verify_bundle,verify_calibration_bundle
import AssemblyApp

def main():
 catalog=json.loads((ROOT/'web/generated/catalog.json').read_text());rows=[]
 for part in catalog['parts']:
  if not part.get('sharedTemplate'):continue
  with tempfile.TemporaryDirectory(prefix='yingzao-spec-zip-') as td:
   base=Path(td);archive=ROOT/'web'/part['downloads']['bundle']
   with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
    for name in z.namelist():
     if (ROOT/name).is_file():assert z.read(name)==(ROOT/name).read_bytes(),name
   path=base/'models'/part['id']/(part['id']+'.FCStd');dependency_closure([path],base)
   d=App.openDocument(str(path));d.recompute();shape=result(d).Shape;assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values());close_all()
  rows.append(part['id']);print('SPEC ZIP',part['id'],flush=True)
 assembly_rows=[]
 for assembly in catalog['assemblies']:
  ident=assembly['id']
  with tempfile.TemporaryDirectory(prefix='yingzao-shared-assembly-zip-') as td:
   base=Path(td)
   with zipfile.ZipFile(ROOT/'web'/assembly['downloads']['bundle']) as z:
    assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
    for name in z.namelist():
     if (ROOT/name).is_file():assert z.read(name)==(ROOT/name).read_bytes(),name
   path=base/'assemblies'/ident/(ident+'.FCStd');dependency_closure([path],base)
   d=App.openDocument(str(path));d.recompute()
   for i in assembly['instances']:
    shape=d.getObject(i['id']).Shape;assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base.resolve()) for doc in App.listDocuments().values());close_all()
  assembly_rows.append(ident);print('RESEARCH ZIP',ident,flush=True)
  verify_bundle(ROOT/'web'/assembly['production']['downloads']['bundle'])
 verify_calibration_bundle(ROOT/'web'/catalog['printing']['calibrationBundle'])
 report=dict(shared_specification_zips=rows,research_assembly_zips=assembly_rows,production_assembly_zips=assembly_rows,calibration_zip_native_files=16,all_dependencies_within_extracted_package=True,source_payloads_match=True,printed=False)
 (ROOT/'reports/shared-templates-package-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('SHARED PACKAGES COMPLETE',flush=True)
if __name__=='__main__':main()
