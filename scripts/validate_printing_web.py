"""Check published local production assets against authoritative payloads.
Run with system Python after export_web.py; optional --http checks the local server.
Native CAD/ZIP reopening is separately done by validate_production.py --bundle.
"""
import argparse,hashlib,json,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--http',action='store_true');args=parser.parse_args()
 web=ROOT/'web';catalog=json.loads((web/'generated/catalog.json').read_text());paths=set();stls=0;cad=0
 def collect(value):
  if isinstance(value,str) and value.startswith('generated/'):paths.add(value)
  elif isinstance(value,dict):
   for v in value.values():collect(v)
  elif isinstance(value,list):
   for v in value:collect(v)
 collect(catalog)
 for path in paths:assert (web/path).is_file(),path
 for a in catalog['assemblies']:
  p=a['production']
  with zipfile.ZipFile(web/p['downloads']['bundle']) as z:
   assert z.testzip() is None
   for name in z.namelist():
    source=ROOT/name
    if source.is_file():assert z.read(name)==source.read_bytes(),name
    if name.endswith('.FCStd'):cad+=1
  for profile in p['profiles']:
   folder=ROOT/'production'/a['id']/('gap020' if profile['id']=='gap020' else 'profiles/'+profile['id'])
   with zipfile.ZipFile(web/profile['downloads']['stlBundle']) as z:
    names=[n for n in z.namelist() if n.endswith('.stl')];assert len(names)==len(profile['instances'])
    for name in names:assert z.read(name)==(folder/'parts'/Path(name).name).read_bytes();stls+=1
 with zipfile.ZipFile(web/catalog['printing']['calibrationBundle']) as z:
  assert z.testzip() is None
  names=[n for n in z.namelist() if n.endswith('.FCStd')];assert len(names)==16
  for name in z.namelist():assert z.read(name)==(ROOT/name).read_bytes()
 lock=json.loads((ROOT/'data/production/research-lock.json').read_text())
 for name,digest in lock.items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
 if args.http:
  def head(path):
   with urlopen(Request('http://127.0.0.1:4173/'+quote(path),method='HEAD'),timeout=15) as r:assert r.status==200,path
  with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(head,sorted(paths)))
 result=dict(research_models=len(catalog['parts']),assemblies=len(catalog['assemblies']),local_assets=len(paths),http_assets_checked=len(paths) if args.http else 0,production_instance_stls_payload_matched=stls,packaged_cad_payloads_matched=cad,calibration_native_files=16,research_files_sha256_unchanged=len(lock),native_zip_reopening='See reports/envelopes/validation.json for affected research, production and candidate ZIPs; unchanged packages in reports/shared-templates-package-validation.json',printed=False,calibrated=False)
 (ROOT/'reports/production-web-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
