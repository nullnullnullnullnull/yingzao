"""Independent read-only checks of candidate CAD, inventories and extracted ZIPs."""
import argparse,json,hashlib,itertools,tempfile,zipfile
from pathlib import Path
from build_models import App,Part,ROOT
from shared_templates import dependency_closure
from validate_complex import close_all,bounds_touch
from register_production import assert_research_unchanged
from envelope_contacts import groups,compare,AREA_TOL
import AssemblyApp,Mesh

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sound(s):return s.isValid() and s.isClosed() and len(s.Solids)==1 and s.Volume>1e-5


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--packages',action='store_true');args=parser.parse_args()
 baseline=json.loads((ROOT/'data/envelopes/baseline.json').read_text());files={p:h for p,h in baseline['geometry_sha256'].items() if p.startswith(('models/','assemblies/','exports/'))}
 assert all(sha(ROOT/p)==h for p,h in files.items());lock=assert_research_unchanged();records=json.loads((ROOT/'reports/envelopes/candidates.json').read_text());parts={p['id']:p for p in json.loads((ROOT/'data/historic-components.json').read_text())};rows=[]
 for r in records:
  path=ROOT/r['cad'];d=App.openDocument(str(path));d.recompute();stock=d.Stock.Shape.copy();assert sound(stock);assert d.SideProfile.FullyConstrained
  step=Part.read(str(path.with_suffix('.step')));assert abs(step.Volume-stock.Volume)<.001
  m=Mesh.Mesh(str(path.with_suffix('.stl')));assert m.isSolid() and not m.hasNonManifolds();close_all()
  src=App.openDocument(str(ROOT/'assemblies'/r['assembly']/(r['assembly']+'.FCStd')));src.recompute();cand=App.openDocument(str(ROOT/r['assembly_cad']));cand.recompute();cfg=json.loads((ROOT/'data/assemblies'/(r['assembly']+'.json')).read_text());shapes={};real={};proxy=[];contact=[];changed=[]
  for item in cfg['instances']:
   k=item['id'];old=src.getObject(k).Shape;new=cand.getObject(k).Shape;assert sound(new);shapes[k]=new.copy();different=old.cut(new).Volume+new.cut(old).Volume
   if item['part']!=r['part']:assert different<1e-5,(r['assembly'],k,'unrelated geometry changed')
   elif different>1e-5:changed.append(k)
   if parts[item['part']].get('object_role')=='relationship_proxy':proxy.append(k)
   else:real[k]=new.copy()
  for k,new in shapes.items():
   if k=='Shua':continue
   old=src.getObject(k).Shape;measurement=compare(src.Shua.Shape,cand.Shua.Shape,new)
   if measurement['old_contact_area_mm2']>AREA_TOL or measurement['new_contact_area_mm2']>AREA_TOL:contact.append(dict(instance=k,**measurement,new_overlap_mm3=new.common(cand.Shua.Shape).Volume))
   assert new.common(cand.Shua.Shape).Volume<1e-5,(k,'candidate added interference')
  nominal_graph,nominal_edges=groups({i['id']:src.getObject(i['id']).Shape.copy() for i in cfg['instances'] if i['id'] not in proxy});graph,candidate_edges=groups(real)
  # Connectivity is diagnostic, never an assertion that proxy-supported scenes
  # are structurally or historically complete.
  rows.append(dict(assembly=r['assembly'],candidate=r['id'],all_single_closed=True,stock_step_matches=True,stock_stl_manifold=True,changed_instances=changed,proxy_instances_excluded_from_connectivity=proxy,baseline_components_without_proxies=nominal_graph,candidate_components_without_proxies=graph,contacts=contact,baseline_contact_edges=nominal_edges,candidate_contact_edges=candidate_edges,lost_contact_instances=[p['instance'] for p in contact if p['contact_lost']],bearing_footprints_preserved=all(p['bearing_footprint_preserved'] for p in contact),contact_review_status='needs_review' if any(p['lost_contact_footprint_mm2']>AREA_TOL for p in contact) else 'preserved',connectivity_is_not_structural_or_locking_validation=True));close_all()
  print('NATIVE CANDIDATE',r['assembly'],r['id'],'contact audit',rows[-1]['contact_review_status'],flush=True)
 zips=[];production_zips=[];research_zips=[]
 if args.packages:
  catalog=json.loads((ROOT/'web/generated/catalog.json').read_text())
  for model in catalog['parts']+catalog['assemblies']:
   for version in model.get('researchVersions',[]):
    archive=ROOT/'web'/version['downloads']['bundle'];assembly=model['id'].startswith('ASM');relative=next(r['assembly_cad'] if assembly else r['cad'] for r in records if (r['assembly'] if assembly else r['part'])==model['id'])
    with tempfile.TemporaryDirectory(prefix='yingzao-candidate-package-') as td:
     base=Path(td)
     with zipfile.ZipFile(archive) as z:
      assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
      for n in z.namelist():
       if (ROOT/n).is_file():assert z.read(n)==(ROOT/n).read_bytes(),n
     dependency_closure([base/relative],base);d=App.openDocument(str(base/relative));d.recompute()
     if assembly:
      for i in model['instances']:assert sound(d.getObject(i['id']).Shape)
     else:assert sound(d.Stock.Shape) and d.Params.EvidenceGrade=='D'
     assert all(not x.FileName or Path(x.FileName).resolve().is_relative_to(base.resolve()) for x in App.listDocuments().values()),'dependency escaped package';close_all()
    zips.append(archive.name);print('CANDIDATE ZIP',archive.name,'verified',flush=True)
  from validate_production import verify_bundle
  for r in records:
   a=next(a for a in catalog['assemblies'] if a['id']==r['assembly'])
   with tempfile.TemporaryDirectory(prefix='yingzao-research-package-') as td:
    base=Path(td)
    with zipfile.ZipFile(ROOT/'web'/a['downloads']['bundle']) as z:
     assert z.testzip() is None and all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist());z.extractall(base)
    path=base/'assemblies'/a['id']/(a['id']+'.FCStd');dependency_closure([path],base);d=App.openDocument(str(path));d.recompute()
    for i in a['instances']:assert sound(d.getObject(i['id']).Shape)
    assert all(not x.FileName or Path(x.FileName).resolve().is_relative_to(base.resolve()) for x in App.listDocuments().values());close_all()
   research_zips.append(a['id']);verify_bundle(ROOT/'web'/a['production']['downloads']['bundle']);production_zips.append(a['id'])
 result=dict(contact_method='opposed coplanar face patches; footprint comparison; edges/points excluded',supersedes='Initial solid-common contact statistics were incorrect; current report recomputed from unchanged CAD',research_geometry_files_byte_unchanged=len(files),research_lock_unchanged=lock,roles=dict(envelopes=4,proxies=4,used_proxy_instances=6,unused_proxy='DL-SUPPORT'),assemblies=rows,candidate_zips_reopened=zips,research_assembly_zips_reopened=research_zips,production_assembly_zips_reopened=production_zips,browser_interaction_tested=False,browser_limitation='Only list_pages tool available; static and HTTP tests are separate',printed=False,historical_shapes_verified=False)
 (ROOT/'reports/envelopes/validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
