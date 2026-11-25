"""Read-only native geometry audit, including every bracket child and actual seats."""
import argparse,json
from itertools import combinations
from build_models import App,ROOT
from build_buildings import dump
import AssemblyApp

def horizontal_area(lower,upper):
 # Only coincident opposed horizontal faces count. Mere side contact or a
 # positive-volume intersection never becomes a bearing footprint certificate.
 lo=[f for f in lower.Faces if type(f.Surface).__name__=='Plane' and f.normalAt(0,0).z>.999999]
 hi=[f for f in upper.Faces if type(f.Surface).__name__=='Plane' and f.normalAt(0,0).z<-.999999]
 area=0
 for a in lo:
  for b in hi:
   if abs(a.CenterOfMass.z-b.CenterOfMass.z)<1e-5:area+=a.common(b).Area
 return area

def audit(doc,reg):
 shapes={m['id']:doc.getObject(m['object']).Shape.copy() for m in reg['members']}
 # Build the graph from individual solids, not logical compound brackets.
 primary=[m for m in reg['members'] if m['layer']<=4];boxes={m['id']:shapes[m['id']].BoundBox for m in primary};neighbors={m['id']:set() for m in primary};contacts=[];collisions=[]
 for a,b in combinations(primary,2):
  ia,ib=a['id'],b['id'];x,y=boxes[ia],boxes[ib]
  if x.XMin>y.XMax+1e-5 or y.XMin>x.XMax+1e-5 or x.YMin>y.YMax+1e-5 or y.YMin>x.YMax+1e-5 or x.ZMin>y.ZMax+1e-5 or y.ZMin>x.ZMax+1e-5:continue
  sa,sb=shapes[ia],shapes[ib];distance=sa.distToShape(sb)[0]
  if distance<1e-5:
   neighbors[ia].add(ib);neighbors[ib].add(ia);contacts.append(dict(a=ia,b=ib,distance_at_output_scale_mm=distance))
   volume=sa.common(sb).Volume
   if volume>1e-6:collisions.append(dict(a=ia,b=ib,volume_at_output_scale_mm3=volume,scope='铺作内部/连续扶壁候选交口' if a['layer']==1 or b['layer']==1 else '梁架/柱额/檩角梁候选交口',status='未加工D级研究交叠，不作为榫卯或承压合格'))
 reachable={k for k in neighbors if k.startswith('COL_')};todo=list(reachable)
 while todo:
  i=todo.pop()
  for j in neighbors[i]-reachable:reachable.add(j);todo.append(j)
 floating=sorted(set(neighbors)-reachable)
 groups={}
 for bracket,ids in reg['bracket_members'].items():
  seen=set();clusters=[]
  for i in ids:
   if i in seen:continue
   todo=[i];seen.add(i);cluster=[]
   while todo:
    j=todo.pop();cluster.append(j)
    for k in (neighbors[j]&set(ids))-seen:seen.add(k);todo.append(k)
   clusters.append(cluster)
  groups[bracket]=dict(component_count=len(ids),internal_contact_groups=clusters,all_children_connected_to_columns=all(i in reachable for i in ids),note='内部组可通过逐件检查的连续枋相连；不得用整朵复合体掩盖断开')
 seats=[]
 for pair in reg['seat_candidates']:
  a,b=shapes[pair['lower']],shapes[pair['upper']];distance=a.distToShape(b)[0];area=horizontal_area(a,b);volume=a.common(b).Volume
  seats.append(dict(**pair,distance_at_output_scale_mm=distance,opposed_horizontal_area_at_output_scale_mm2=area,intersecting_volume_at_output_scale_mm3=volume,seat_status='horizontal_face_candidate' if area>1e-6 else 'overlap_requires_joint_review' if volume>1e-6 else 'side_contact_only' if distance<1e-5 else 'gap',bearing_capacity_verified=False))
 runs=[]
 for run in reg['continuous_fang_runs']:
  distances=[shapes[a].distToShape(shapes[b])[0] for a,b in zip(run['members'],run['members'][1:])]
  runs.append(dict(id=run['id'],member_count=len(run['members']),end_distances_at_output_scale_mm=distances,continuous=all(d<1e-5 for d in distances)))
 assert all(r['continuous'] for r in runs)
 return dict(primary_floating_candidates=floating,all_primary_connected_to_column_candidates=not floating,bracket_children_checked=True,logical_brackets_not_used_as_graph_nodes=True,bracket_groups=groups,bracket_seat_candidates=seats,continuous_fang_checks=runs,contact_candidates=contacts,positive_volume_primary_intersections=collisions,seat_status_counts={k:sum(s['seat_status']==k for s in seats) for k in ['horizontal_face_candidate','overlap_requires_joint_review','side_contact_only','gap']})

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('variant');args=p.parse_args();folder=ROOT/'assemblies/buildings'/args.variant;doc=App.openDocument(str(folder/(args.variant+'.FCStd')));doc.recompute();reg=json.loads((folder/'members.json').read_text());result=audit(doc,reg);dump(ROOT/'tmp'/(args.variant+'-bracket-probe.json'),result);print(args.variant,'floating',result['primary_floating_candidates'],'seats',result['seat_status_counts']);App.closeDocument(doc.Name)
