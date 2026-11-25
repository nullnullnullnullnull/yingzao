"""Continuous translational pair checks using native swept boundary prisms.

The swept set is covered by the start solid and the extrusion of each boundary
face. Intersect every prism, rather than sampling positions that can jump over
thin obstructions. This does not cover rotation or whole-assembly feasibility.
"""
from build_models import App,Part
from validate_complex import bounds_touch
TOL=1e-5

def translated(shape,delta):
 s=shape.copy();s.translate(delta);return s

def overlap_volume(a,b):
 try:common=a.common(b)
 except Exception:return None
 return 0 if common.isNull() else common.Volume

def segment_clear(shape,obstacle,delta):
 end=translated(shape,delta);bounds=shape.BoundBox;bounds.add(end.BoundBox)
 if not bounds_touch(bounds,obstacle.BoundBox):return True
 start=overlap_volume(shape,obstacle)
 if start is None:return None
 if start>TOL:return False
 for face in shape.Faces:
  if type(face.Surface).__name__=='Plane':
   u0,u1,v0,v1=face.ParameterRange;n=face.normalAt((u0+u1)/2,(v0+v1)/2)
   if abs(n.dot(delta))<1e-9:continue
  try:sweep=face.extrude(delta)
  except Exception:return None
  if sweep.isNull() or not sweep.isValid():return None
  if bounds_touch(sweep.BoundBox,obstacle.BoundBox):
   volume=overlap_volume(sweep,obstacle)
   if volume is None:return None
   if volume>TOL:return False
 return True

def search_pair(male,female):
 bb=Part.makeCompound([male,female]).BoundBox;length=max(bb.XLength,bb.YLength,bb.ZLength)*2+2
 directions=[App.Vector(*d) for d in [(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)]]
 attempts=0
 for v in directions:
  attempts+=1;delta=v*length
  if segment_clear(male,female,delta) is True:return dict(status='continuous_translation_clear',translations=[list(delta)],attempts=attempts,rotation_tested=False)
 # Short release followed by full withdrawal, with both segments swept.
 for v in directions:
  for distance in [.25,.5,1,2,5]:
   first=v*distance;attempts+=1
   if segment_clear(male,female,first) is not True:continue
   released=translated(male,first)
   for w in directions:
    if abs(v.dot(w))>.9:continue
    second=w*length;attempts+=1
    if segment_clear(released,female,second) is True:return dict(status='continuous_two_step_clear',translations=[list(first),list(second)],attempts=attempts,rotation_tested=False)
 return dict(status='pending_no_verified_translation',attempts=attempts,rotation_tested=False)
