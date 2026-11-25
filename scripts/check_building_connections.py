"""Explicit column/fang/beam/purlin/rafter interfaces, independent of graph reachability."""
from build_models import App,Part
from check_building_brackets import horizontal_area

def check_interfaces(doc,reg,case):
 p=doc.Params;scale=p.OutputScale;shapes={m['id']:doc.getObject(m['object']).Shape for m in reg['members']};result={}
 columns=[]
 for m in reg['members']:
  if not m['id'].startswith('COL_'):continue
  key=m['id'][4:];root=shapes['DG_'+key+'_Root'];z=doc.Params.evalExpression(m['columnHeadDatum'][2].replace('ColumnHeight','Params.ColumnHeight').replace('RiseAtCorner','Params.RiseAtCorner'))*scale
  area=horizontal_area(shapes[m['id']],root);assert area>1e-6,(m['id'],'no actual horizontal root seat')
  assert abs(shapes[m['id']].optimalBoundingBox(False).ZMax-z)<1e-5,(m['id'],shapes[m['id']].optimalBoundingBox(False).ZMax,z)
  columns.append(dict(column=m['id'],root='DG_'+key+'_Root',horizontal_contact_area_at_output_scale_mm2=area,top_datum_matches=True,capacity_verified=False))
 result['column_head_seats']=columns
 expected=p.ColumnHeight+p.BracketHeight+p.RoofRise
 actual=p.RidgeZ+p.PurlinRadius if case=='DL' else p.RidgeZ-p.PurlinRadius
 assert abs(actual-expected)<1e-7
 result['source_height_datum']=dict(actual_mm=actual,expected_mm=expected,datum='脊槫上皮' if case=='DL' else '脊槫下皮',matches=True)
 # Direct designated purlin seats; curved/uncut nodes are never called full footprints.
 pairs=[]
 for sy in [-1,1]:
  for i in [1,2]:
   pairs.append((f'PURLIN_0_1',f'RIDGE_POST_X{i}'))
   pairs.append((f'PURLIN_1_{sy}',f'PING_X{i}'))
   if case=='ZG':pairs.append((f'PURLIN_2_{sy}',f'FOUR_X{i}'))
   edge=3 if case=='ZG' else 2;last=3 if case=='ZG' else 2
   pairs.append((f'PURLIN_{edge}_{sy}',f'DG_X{i}_Y{0 if sy<0 else last}_A_OuterTi'))
 purlins=[]
 for a,b in dict.fromkeys(pairs):
  distance=shapes[a].distToShape(shapes[b])[0];assert distance<1e-5,(a,b,distance)
  purlins.append(dict(purlin=a,support=b,distance_at_output_scale_mm=distance,status='直接承托候选；圆槫仍需核 saddle/替木交口，非承压认证'))
 result['designated_purlin_seats']=purlins
 # Verify support in a declared end zone, not merely anywhere on a long rafter.
 supports={m['id']:shapes[m['id']] for m in reg['members'] if m['layer']==4}
 rafter_seats=[]
 def boxdistance(a,b):
  return sum(max(getattr(a,f'{k}Min')-getattr(b,f'{k}Max'),getattr(b,f'{k}Min')-getattr(a,f'{k}Max'),0)**2 for k in 'XYZ')
 for m in reg['members']:
  if m['layer']!=5:continue
  o=doc.getObject(m['object']);radius=o.Radius.Value;height=o.Height.Value;length=min(height,6*radius)
  for end in [0,1]:
   zone=Part.makeCylinder(radius,length);zone.Placement=o.Placement.multiply(App.Placement(App.Vector(0,0,0 if end==0 else height-length),App.Rotation()))
   ranked=sorted(supports,key=lambda k:boxdistance(zone.BoundBox,supports[k].BoundBox))
   d,k=float('inf'),None
   for candidate in ranked:
    if boxdistance(zone.BoundBox,supports[candidate].BoundBox)>d*d+1e-10:break
    candidate_distance=zone.distToShape(supports[candidate])[0]
    if candidate_distance<d:d,k=candidate_distance,candidate
    if d<1e-5:break
   rafter_seats.append(dict(rafter=m['id'],end=end,support_candidate=k,distance_at_output_scale_mm=d,status='end_zone_contact_candidate' if d<1e-5 else 'unverified_gap',end_zone='椽料端部6倍半径范围；含D级备料搭接，不等于端面或榫卯合格',machining_verified=False))
 result['rafter_end_zone_seats']=rafter_seats;result['rafter_end_zone_gaps']=[r for r in rafter_seats if r['status']=='unverified_gap']
 result['historical_roof_corner_members_verified']=False
 return result
