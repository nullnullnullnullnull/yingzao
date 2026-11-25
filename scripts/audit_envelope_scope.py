"""Ensure contact repair never promotes envelopes/proxies to historical parts."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 paths=['data/historic-components.json','data/envelopes/evidence.json','reports/envelopes/candidates.json','reports/envelopes/validation.json'];read=lambda p:json.loads((ROOT/p).read_text())
 specs=read(paths[0]);objects=[s for s in specs if s['id'].endswith(('-SHUA','-SUPPORT'))];candidates=read(paths[2]);contacts=read(paths[3]);rows=[]
 assert len(objects)==8 and len(candidates)==8
 for s in objects:
  assert s['manufacturing_role'] in ['excluded_proxy','research_sample_only']
 for c in candidates:
  assert c['grade']=='D' and not c['historical_shape_verified'] and not c['default_replaced'] and not c['production_eligible']
 for n in range(6,10):
  ident=f'ASM-{n:03}';p=f'data/production/interfaces/{ident}.json';paths.append(p);reg=read(p)
  assert not any(i['part'].endswith(('-SHUA','-SUPPORT')) for i in reg['instances'])
  selected=[r for r in contacts['assemblies'] if r['assembly']==ident];d2=next(r for r in selected if r['candidate']=='profile-d2');assert d2['contact_review_status']=='preserved' and d2['bearing_footprints_preserved']
  rows.append(dict(assembly=ident,candidate_contact_status=d2['contact_review_status'],historical_shape_verified=False,real_rear_support_verified=False,exclusions=reg['excluded_instances']))
 out=dict(issue='13',status='external_dependency',source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},cases=rows,unresolved=read(paths[1])['cases'],candidate_versions_checked=8,role_objects_checked=8,geometry_changed=False)
 (ROOT/'reports/issues/13.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS scope separation: eight roles/eight candidates/four D2')
if __name__=='__main__':main()
