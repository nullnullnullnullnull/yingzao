"""Saved-CAD validation; geometry contacts are candidates, not bearing certification."""
import argparse,json,hashlib,tempfile,shutil
from pathlib import Path
from itertools import combinations
from build_models import App,Part,ROOT
from build_buildings import dump
from validate_buildings import bbox
import AssemblyApp

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def baseline():
 lock=json.loads((ROOT/'reports/buildings/ZG-DL-baseline.json').read_text())['locked_assets']
 changed=[p for p,h in lock.items() if sha(ROOT/p)!=h]
 assert not changed,changed
 return len(lock)
def broad(a,b,tol=1e-5):
 a,b=a.BoundBox,b.BoundBox
 return a.XMin<=b.XMax+tol and b.XMin<=a.XMax+tol and a.YMin<=b.YMax+tol and b.YMin<=a.YMax+tol and a.ZMin<=b.ZMax+tol and b.ZMin<=a.ZMax+tol

def verify(cfg,v):
 ident=v['id'];folder=ROOT/'assemblies/buildings'/ident;path=folder/(ident+'.FCStd');reg=json.loads((folder/'members.json').read_text())
 checked_source_sha=sha(path)
 doc=App.openDocument(str(path));doc.recompute();assert doc.Assembly.TypeId=='Assembly::AssemblyObject';assert doc.Params.Explode==0
 errors=[o.Name for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State];assert not errors,errors
 for k,p in v['parameters'].items():assert abs(getattr(doc.Params,k)-p['value'])<1e-7,k
 for o in doc.Objects:
  if o.TypeId=='App::Link':
   target=o.LinkedObject
   if target:assert target.Document.Name==doc.Name,('external link',o.Name)
 assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')
 objects={m['id']:doc.getObject(m['object']) for m in reg['members']};assert sum(k.startswith('COL_') for k in objects)==12
 for k,o in objects.items():assert not o.Shape.isNull() and o.Shape.isValid() and o.Shape.Solids and all(s.isClosed() and s.Volume>0 for s in o.Shape.Solids),k
 shapes={k:o.Shape.copy() for k,o in objects.items()};boxes={k:bbox(s) for k,s in shapes.items()};vols={k:s.Volume for k,s in shapes.items()}
 scale=doc.Params.OutputScale;doc.Params.OutputScale=scale/2;doc.recompute()
 for k,o in objects.items():
  assert o.Shape.isValid(),k
  assert abs(o.Shape.Volume/vols[k]*8-1)<1e-5,('scale volume',k)
  assert all(abs(a*2-b)<1e-4 for a,b in zip(bbox(o.Shape),boxes[k])),('scale coordinates',k)
 doc.Params.OutputScale=scale;doc.recompute()
 tests=[]
 for p,delta,probe in [('MidBay',20,'COL_X3_Y0'),('DepthMid',20,'MAIN_X1'),('RoofRise',20,'RIDGE_POST_X1')]:
  old=getattr(doc.Params,p);before=bbox(objects[probe].Shape);setattr(doc.Params,p,old+delta);doc.recompute()
  assert objects[probe].Shape.isValid() and any(abs(a-b)>1e-5 for a,b in zip(before,bbox(objects[probe].Shape))),p
  tests.append(dict(parameter=p,delta_mm=delta,probe=probe,passed=True));setattr(doc.Params,p,old);doc.recompute()
 doc.Params.Explode=1;doc.recompute()
 for m in reg['members']:
  k=m['id'];b=bbox(objects[k].Shape);expected=m['layer']*doc.Params.LayerSpacing*scale
  assert all(abs(b[i]-boxes[k][i]-(expected if i in [2,5] else 0))<1e-4 for i in range(6)),('explode',k)
  assert abs(objects[k].Shape.Volume/vols[k]-1)<1e-6,k
 doc.Params.Explode=0;doc.recompute()
 from check_building_brackets import audit,horizontal_area
 detail=audit(doc,reg)
 intersects=detail['positive_volume_primary_intersections'];edges=detail['contact_candidates'];floating=detail['primary_floating_candidates']
 supports=[]
 for i in [1,2]:
  for j in ([0,3] if cfg['id']=='BLD-ZG' else [0,2]):
   a,b=f'MAIN_X{i}',f'DG_X{i}_Y{j}_A_InnerTi';distance=shapes[a].distToShape(shapes[b])[0]
   area=horizontal_area(shapes[b],shapes[a]);supports.append(dict(member=a,support=b,distance_at_output_scale_mm=distance,candidate_contact=distance<1e-5,opposed_horizontal_area_at_output_scale_mm2=area,footprint_verified=False))
 assert all(s['candidate_contact'] and s['opposed_horizontal_area_at_output_scale_mm2']>1e-6 for s in supports),supports
 comp=Part.makeCompound(list(shapes.values()))
 result=dict(variant=ident,member_count=len(objects),columns=12,native_assembly=True,self_contained_internal_links=True,source_sha256=checked_source_sha,all_saved_members_valid_closed=True,all_sketches_fully_constrained=True,source_scale=scale,half_scale_coordinates_and_volumes=True,parameter_checks=tests,native_explosion_preserves_shapes=True,bbox_at_output_scale_mm=bbox(comp),primary_support_candidates=supports,contact_candidates=edges,primary_floating_candidates=floating,all_primary_connected_to_column_candidates=not floating,positive_volume_primary_intersections=intersects,
 collision_scope='柱额/铺作每个子件/连续枋/主梁/上架/檩角梁全对；水平对向承托面、侧碰与交叠分别报告；椽列门窗围护另列，不作承压认证。',historical_joinery_verified=False,historical_inventory_verified=False,structural_analysis=False,printed=False,baseline_assets_unchanged=baseline(),roof_outline_and_rafter_topology_require_script_rebuild=True)
 result.update(detail)
 from check_building_connections import check_interfaces
 result.update(check_interfaces(doc,reg,cfg["id"].split("-")[1]))
 assert not floating, floating
 assert detail["seat_status_counts"]["gap"]==0 and detail["seat_status_counts"]["side_contact_only"]==0
 saved_names={k:o.Name for k,o in objects.items()};saved_types={k:o.TypeId for k,o in objects.items()}
 App.closeDocument(doc.Name)
 with tempfile.TemporaryDirectory(prefix='yingzao-zgdl-move-') as tmp:
  new=Path(tmp)/ident;shutil.copytree(folder,new);moved=App.openDocument(str(new/path.name));moved.recompute()
  for k,name in saved_names.items():assert moved.getObject(name).Shape.isValid()
  App.closeDocument(moved.Name)
 assert sha(path)==checked_source_sha,'source changed during validation'
 result['moved_directory_reopen']=True
 dump(ROOT/'reports/buildings'/(ident+'-validation.json'),result)
 print('VERIFIED',ident,len(objects),'members;',len(intersects),'unmachined intersections;',len(floating),'floating candidates',flush=True)
 return {m['id']:dict(bounds=boxes[m['id']],volume=vols[m['id']],shape_kind=saved_types[m['id']],properties=m['properties']) for m in reg['members']}

def main(case):
 cfg=json.loads((ROOT/'data/buildings'/(case+'.json')).read_text());results={v['id']:verify(cfg,v) for v in cfg['variants']};a,b=results.values();ids=sorted(set(a)|set(b));members=[]
 for k in ids:
  missing=k not in a or k not in b;reasons=[]
  if missing:reasons=['topology']
  else:
   if any(abs((a[k]['bounds'][i+3]-a[k]['bounds'][i])-(b[k]['bounds'][i+3]-b[k]['bounds'][i]))>.0001 for i in range(3)):reasons.append('dimensions')
   if any(abs((a[k]['bounds'][i+3]+a[k]['bounds'][i])-(b[k]['bounds'][i+3]+b[k]['bounds'][i]))>.0001 for i in range(3)):reasons.append('position')
   if a[k]['properties']!=b[k]['properties']:reasons.append('interpretation')
  members.append(dict(id=k,changed=bool(reasons),reasons=reasons,left_bbox_mm=a.get(k,{}).get('bounds'),right_bbox_mm=b.get(k,{}).get('bounds'),left_volume_mm3=a.get(k,{}).get('volume'),right_volume_mm3=b.get(k,{}).get('volume')))
 dump(ROOT/'reports/buildings'/(case+'-differences.json'),dict(left=cfg['variants'][0]['id'],right=cfg['variants'][1]['id'],stable_ids_match=set(a)==set(b),members=members,note='默认1:50源模型比较；包围盒尺寸/位置与证据解释差异分列，不代表历史精度排序。'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case',choices=['ZG','DL']);main(p.parse_args().case)
