"""Actual catalogue source packages: payload identity and isolated native reopen."""
import json,tempfile,zipfile,hashlib
from pathlib import Path
from build_models import App,ROOT
from validate_complex import close_all
from validate_shared_packages import main as shared
from validate_candidate_packages import main as candidates
import AssemblyApp

def main():
 shared();candidates();index=json.loads((ROOT/'web/generated/buildings/index.json').read_text());rows=[]
 for v in index['variants']:
  archive=ROOT/'web'/v['downloads']['bundle']
  with tempfile.TemporaryDirectory(prefix='yingzao-building-final-package-') as td:
   base=Path(td).resolve()
   with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
    for n in z.namelist():
     if (ROOT/n).is_file():assert z.read(n)==(ROOT/n).read_bytes(),('stale source payload',n)
    z.extractall(base)
   cad=base/'assemblies/buildings'/v['id']/(v['id']+'.FCStd');d=App.openDocument(str(cad));d.recompute()
   for i in v['instances']:
    s=d.getObject(i['object']).Shape;assert s.isValid() and all(x.isClosed() for x in s.Solids);assert abs(s.Volume/i['volume']-1)<1e-7
   assert all(not doc.FileName or Path(doc.FileName).resolve().is_relative_to(base) for doc in App.listDocuments().values());close_all()
  rows.append(dict(variant=v['id'],members=len(v['instances']),sha256=hashlib.sha256(archive.read_bytes()).hexdigest()));print('BUILDING ZIP',v['id'],flush=True)
 (ROOT/'reports/building-package-validation.json').write_text(json.dumps(dict(variants=rows,actual_zip_reopened=True,source_payloads_match=True),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
