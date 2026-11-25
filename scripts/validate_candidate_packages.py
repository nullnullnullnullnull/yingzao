"""Reopen candidate ZIP payloads without rerunning expensive contact audits."""
import argparse,hashlib,json,tempfile,zipfile
from pathlib import Path
from build_models import App,ROOT
from shared_templates import dependency_closure
from validate_complex import close_all
import AssemblyApp

def main():
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='+');args=p.parse_args();catalog=json.loads((ROOT/'web/generated/catalog.json').read_text());records=json.loads((ROOT/'reports/envelopes/candidates.json').read_text());rows=[]
 for model in catalog['parts']+catalog['assemblies']:
  if args.only and model['id'] not in args.only:continue
  for v in model.get('researchVersions',[]):
   r=next(r for r in records if (r['assembly'] if model['id'].startswith('ASM') else r['part'])==model['id'] and r['id']==v['id']);relative=r['assembly_cad'] if model['id'].startswith('ASM') else r['cad'];archive=ROOT/'web'/v['downloads']['bundle']
   with tempfile.TemporaryDirectory(prefix='yingzao-candidate-zip-') as td:
    base=Path(td).resolve()
    with zipfile.ZipFile(archive) as z:
     assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
     for n in z.namelist():
      if (ROOT/n).is_file():assert z.read(n)==(ROOT/n).read_bytes(),n
    dependency_closure([base/relative],base);d=App.openDocument(str(base/relative));d.recompute();objects=[d.getObject(i['id']) for i in model['instances']] if model.get('instances') else [d.Stock]
    assert all(o.Shape.isValid() and o.Shape.isClosed() and len(o.Shape.Solids)==1 for o in objects)
    assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base) for doc in App.listDocuments().values());close_all()
   rows.append(dict(model=model['id'],version=v['id'],archive=archive.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),native_reopened=True));print('ZIP',model['id'],v['id'],flush=True)
 out=ROOT/'reports/candidate-package-validation.json';out.write_text(json.dumps(dict(packages=rows,payload_matches_source=True,dependencies_inside_extraction=True),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
