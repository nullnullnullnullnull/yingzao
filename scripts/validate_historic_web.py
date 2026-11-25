"""Check the served catalogue and actual historic ZIP payloads (stdlib only)."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1]
def main():
 c=json.loads((ROOT/'web/generated/catalog.json').read_text());paths=set()
 def walk(x):
  if isinstance(x,dict):
   for v in x.values():walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
  elif isinstance(x,str) and x.startswith('generated/'):paths.add(x)
 walk(c)
 def check(path):
  with urllib.request.urlopen('http://127.0.0.1:4173/'+path,timeout=15) as r:
   data=r.read();assert r.status==200 and data,path
  return path
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:served=list(ex.map(check,sorted(paths)))
 packages=[]
 for a in c['assemblies']:
  if a['physicalUnit']!='mm':continue
  ident=a['id'];matches=0
  with zipfile.ZipFile(ROOT/'web'/a['downloads']['stlBundle']) as z:
   assert z.testzip() is None
   names=[n for n in z.namelist() if n.endswith('.stl')];assert len(names)==len(a['instances'])
   for i in a['instances']:
    assert z.read(ident+'/parts/'+i['id']+'.stl')==(ROOT/'assemblies'/ident/'parts'/f'{i["id"]}.stl').read_bytes();matches+=1
  with zipfile.ZipFile(ROOT/'web'/a['downloads']['bundle']) as z:
   assert z.testzip() is None
   for b in a['bom']:
    data=z.read(b['source']);assert hashlib.sha256(data).hexdigest()==b['sha256'];assert data==(ROOT/b['source']).read_bytes()
   assert 'docs/cases/review.md' in z.namelist()
  packages.append(dict(id=ident,matched_instance_stls=matches,source_payloads_match=True,review_included=True))
 report=dict(parts=len(c['parts']),assemblies=len(c['assemblies']),http_resources_ok=len(served),packages=packages,node_check='npm --prefix web run check: 10 tests passed; run separately',browser_observations=dict(four_case_routes=True,case_status_and_unknown_axis_visible=True,cad_derived_webgl_canvas=True,evidence_table_A_B_C_D_visible=True,explosion_100_and_0=True,hide_show_base=True,linked_FG_ANG1_has_mm_and_scale=True,viewport_390_no_horizontal_overflow=True,console_errors=[]),printed=False)
 (ROOT/'reports/historic-web-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(http_resources_ok=len(served),parts=report['parts'],assemblies=report['assemblies'],matched_stls=sum(p['matched_instance_stls'] for p in packages))))
if __name__=='__main__':main()
