"""Opposed face contact patches for research envelopes (not structural proof).

Solid-solid Common intentionally discards zero-volume face contact. Measure
opposed, coplanar face pairs instead, excluding edge/point-only touching.
"""
from build_models import App
from validate_complex import bounds_touch,face_cache
AREA_TOL=1e-5

def patches(a,b):
 result=[]
 for fa,na,ca,ba in face_cache(a):
  for fb,nb,cb,bb in face_cache(b):
   if na.dot(nb)>-.999999 or abs((ca-cb).dot(na))>1e-5 or not bounds_touch(ba,bb):continue
   common=fa.common(fb)
   for face in common.Faces:
    if face.Area>AREA_TOL:result.append((face,na))
 return result

def metrics(a,b):
 contacts=patches(a,b)
 return dict(area_mm2=sum(f.Area for f,n in contacts),bearing_area_mm2=sum(f.Area for f,n in contacts if abs(n.z)>1e-6),patch_count=len(contacts))

def compare(old,new,peer):
 before=metrics(old,peer);after=metrics(new,peer)
 current=patches(new,peer);lost=0;lost_bearing=0
 for face,normal in patches(old,peer):
  # Faces of equal area can still move: preserve the actual contact footprint.
  remaining=face
  for replacement,n in current:
   if remaining.isNull() or remaining.Area<=AREA_TOL:break
   remaining=remaining.cut(replacement)
  area=0 if remaining.isNull() else remaining.Area
  lost+=area
  if abs(normal.z)>1e-6:lost_bearing+=area
 return dict(old_contact_area_mm2=before['area_mm2'],new_contact_area_mm2=after['area_mm2'],old_bearing_area_mm2=before['bearing_area_mm2'],new_bearing_area_mm2=after['bearing_area_mm2'],lost_contact_footprint_mm2=lost,lost_bearing_footprint_mm2=lost_bearing,contact_lost=before['area_mm2']>AREA_TOL and after['area_mm2']<=AREA_TOL,bearing_footprint_preserved=lost_bearing<=AREA_TOL)

def groups(shapes):
 keys=list(shapes);neighbors={k:set() for k in keys};edges=[]
 for ai,a in enumerate(keys):
  for b in keys[ai+1:]:
   if not bounds_touch(shapes[a].BoundBox,shapes[b].BoundBox):continue
   area=metrics(shapes[a],shapes[b])['area_mm2']
   if area>AREA_TOL:neighbors[a].add(b);neighbors[b].add(a);edges.append(dict(a=a,b=b,area_mm2=area))
 pending=set(keys);components=[]
 while pending:
  todo=[min(pending)];component=[]
  while todo:
   key=todo.pop()
   if key not in pending:continue
   pending.remove(key);component.append(key);todo.extend(neighbors[key]&pending)
  components.append(sorted(component))
 return components,edges
