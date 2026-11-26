"""Whole-building cross-member BRep intersection inventory, without invented cuts."""
import json,itertools,hashlib
from collections import Counter
from build_models import App,ROOT
from validate_complex import close_all
import AssemblyApp

def main():
 variants=[]
 for ident in ['FG-2007','FG-TALK']:
  folder=ROOT/'assemblies/buildings'/ident;reg=json.loads((folder/'members.json').read_text());cad=folder/(ident+'.FCStd');d=App.openDocument(str(cad));d.recompute();members=[]
  for m in reg['members']:
   s=d.getObject(m['object']).Shape;assert s.isValid() and s.Volume>0,m['id'];members.append((m,s,s.BoundBox))
  ordered=sorted(members,key=lambda x:x[2].XMin);rows=[];unknown=[];candidates=0
  for ai,(a,sa,ba) in enumerate(ordered):
   for b,sb,bb in ordered[ai+1:]:
    if bb.XMin>=ba.XMax:break
    if min(ba.YMax,bb.YMax)<=max(ba.YMin,bb.YMin) or min(ba.ZMax,bb.ZMax)<=max(ba.ZMin,bb.ZMin):continue
    candidates+=1
    try:
     common=sa.common(sb)
    except Exception as e:
     unknown.append(dict(a=a['id'],b=b['id'],reason=str(e)));continue
    if not common.isNull() and not common.isValid():
     unknown.append(dict(a=a['id'],b=b['id'],reason='invalid native boolean result'));continue
    v=0 if common.isNull() else common.Volume
    if v>1e-5:rows.append(dict(a=a['id'],b=b['id'],layers=[a['layer'],b['layer']],review_group='schematic_enclosure' if 7 in [a['layer'],b['layer']] else 'rafter_interfaces' if 5 in [a['layer'],b['layer']] else 'bracket_interfaces' if 1 in [a['layer'],b['layer']] else 'ceiling_interfaces' if 6 in [a['layer'],b['layer']] else 'primary_timber_interfaces',volume_mm3=v,fraction_of_smaller_member=v/min(sa.Volume,sb.Volume),bbox_centre_mm=list(common.BoundBox.Center),interpretation='unmachined overlap candidate; not verified traditional joinery'))
   if ai%100==0:print('BUILDING',ident,ai,'/',len(ordered),'candidates',candidates,'positive',len(rows),flush=True)
  primary=sum(r['layers'][0] in [0,2,3,4] and r['layers'][1] in [0,2,3,4] for r in rows)
  old=json.loads((ROOT/'reports/buildings'/(ident+'-validation.json')).read_text());assert primary==len(old['positive_volume_primary_intersections']),(ident,primary)
  counts=Counter('/'.join(map(str,sorted(r['layers']))) for r in rows)
  output=dict(variant=ident,member_count=len(members),all_cross_member_pair_count=len(members)*(len(members)-1)//2,broad_phase_candidates=candidates,positive_intersections=rows,unknown_pairs=unknown,primary_positive_count=primary,layer_pair_counts=dict(counts),review_group_counts=dict(Counter(r['review_group'] for r in rows)),internal_intersections_within_compound_members_checked=False,traditional_joinery_verified=False,production_release_approved=False,source_sha256={cad.relative_to(ROOT).as_posix():hashlib.sha256(cad.read_bytes()).hexdigest(),(folder/'members.json').relative_to(ROOT).as_posix():hashlib.sha256((folder/'members.json').read_bytes()).hexdigest()})
  target=ROOT/'reports/issues'/('15-'+ident+'.json');target.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n');variants.append(dict(variant=ident,positive_count=len(rows),primary_positive_count=primary,additional_positive_count=len(rows)-primary,unknown_count=len(unknown),layer_pair_counts=dict(counts)));close_all()
 (ROOT/'reports/issues/15.json').write_text(json.dumps(dict(issue='15',status='partial',variants=variants,geometry_changed=False,production_release_approved=False,remaining=['classify actual joints against measured sections','internal compound bracket intersections','machine and validate historical joinery before printing']),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
