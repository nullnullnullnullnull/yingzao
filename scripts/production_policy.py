"""Pure, replayable and source-bound local machining policy."""
from collections import Counter

def apply(reg,policy):
 ident=reg['assembly'];disabled=policy['disabled_males'].get(ident,{});regions=policy.get('disabled_interfaces',{}).get(ident,{});overrides=policy.get('interface_overrides',{}).get(ident,{})
 if regions or overrides:assert policy.get('regional_source_files',{}).get(ident)==reg['source_files'],'Regional policy references changed CAD; re-audit face selection'
 known={r['id'] for r in reg['contacts']};assert set(overrides)<=known,'Unknown regional override'
 for r in reg['contacts']:
  automatic=r.get('automatic_assignment') or dict(male=r.get('candidate_male',r['male']),female=r.get('candidate_female',r['female']),male_face=r.get('male_face'),female_face=r.get('female_face'),normal=r.get('normal'))
  if r.get('automatic_assignment') and r['id'] not in overrides:
   r['candidate_male']=automatic['male'];r['candidate_female']=automatic['female'];r['male_face']=automatic['male_face'];r['female_face']=automatic['female_face'];r['normal']=automatic['normal']
   for field in ['automatic_assignment','compensation_method','machining_reason']:r.pop(field,None)
   if r['status']=='supported_planar_transverse_wall':r['male']=automatic['male'];r['female']=automatic['female']
  if r['id'] in overrides:
   assert automatic['male'] and automatic['female'] and r.get('clearance_fraction') in [.5,1],'Only registered transverse fit walls may be overridden'
   o=overrides[r['id']];owner=o.get('machining_part',automatic['male']);assert owner in [automatic['male'],automatic['female']],'Override must remain on the same registered interface'
   r['automatic_assignment']=automatic
   reverse=owner!=automatic['male'];r['candidate_male']=owner;r['candidate_female']=automatic['male'] if reverse else automatic['female'];r['male_face']=automatic['female_face'] if reverse else automatic['male_face'];r['female_face']=automatic['male_face'] if reverse else automatic['female_face'];r['normal']=[-v for v in automatic['normal']] if reverse else automatic['normal']
   r['compensation_method']=o['method'];r['machining_reason']=o['reason'];assert o['method'] in ['face_affine','rounded_patch'],'Unsupported compensation method'
  candidate=r.get('candidate_male',r['male'])
  if candidate in disabled or r['id'] in regions:
   r['candidate_male']=candidate;r['candidate_female']=r.get('candidate_female',r['female']);r['male']=None;r['female']=None;r['status']='pending_native_boolean_limit';r['reason']=regions.get(r['id'],disabled.get(candidate))
  elif r['id'] in overrides or (r['status']=='pending_native_boolean_limit' and candidate):
   r['male']=candidate;r['female']=r['candidate_female'];r['status']='supported_planar_transverse_wall';r.pop('reason',None)
 reg['summary']=dict(Counter(r['status'] for r in reg['contacts']))
 return reg
