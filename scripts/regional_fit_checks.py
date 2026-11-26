"""Checks applied to every named export containing audited regional strategies."""
from build_models import App,Part

def dense_points(face):
 pts=[v.Point for v in face.Vertexes]+[e.valueAt((e.FirstParameter+e.LastParameter)/2) for e in face.Edges]
 verts,tris=face.tessellate(.03)
 for t in tris:
  a,b,c=[verts[i] for i in t]
  for weights in [(1/3,1/3,1/3),(.8,.1,.1),(.1,.8,.1),(.1,.1,.8)]:pts.append(a*weights[0]+b*weights[1]+c*weights[2])
 return list({tuple(round(v,9) for v in p):p for p in pts}.values())


def surface_only(shape):
 if shape.isNull() or not shape.Faces:return Part.Shape()
 return shape.Faces[0] if len(shape.Faces)==1 else Part.makeCompound(shape.Faces)
def subtract_surface(shape,solid):
 faces=[]
 if shape.isNull():return Part.Shape()
 for face in shape.Faces:
  result=face.cut(solid)
  if not result.isNull():faces.extend(result.Faces)
 return surface_only(Part.makeCompound(faces)) if faces else Part.Shape()

def clip(surface,solid):
 if surface.isNull() or not surface.Faces:return Part.Shape()
 result=surface.common(solid)
 if result.isNull() or not result.Faces:return Part.Shape()
 return result.Faces[0] if len(result.Faces)==1 else Part.makeCompound(result.Faces)
def area(shape):return 0 if shape.isNull() else shape.Area

def validate(doc,objects,reg,gap,scale):
 regional=[r for r in reg['contacts'] if r['male'] and r.get('compensation_method')=='rounded_patch']
 if not regional:return None
 assert abs(doc.PrintProfile.FitClearanceMm-gap)<1e-9 and abs(doc.PrintProfile.OutputScaleFactor-scale)<1e-9
 nominal={i['id']:doc.getObject('Nominal_'+i['id']).Shape for i in reg['instances']};shapes={k:o.Shape for k,o in objects.items()};owners={r['male'] for r in regional};dense=[];bands=[]
 for r in reg['contacts']:
  if not r['male']:continue
  patch=nominal[r['a']].Faces[r['face_a']-1].common(nominal[r['b']].Faces[r['face_b']-1])
  if gap:
   b=patch.BoundBox;pad=max(gap*r['clearance_fraction'],gap*doc.PrintProfile.EdgeReliefFactor,doc.PrintProfile.ToolOutwardMm)+1e-6
   bands.append((r['male'],Part.makeBox(b.XLength+2*pad,b.YLength+2*pad,b.ZLength+2*pad,App.Vector(b.XMin-pad,b.YMin-pad,b.ZMin-pad))))
  if r.get('compensation_method')!='rounded_patch':continue
  points=[p for face in patch.Faces for p in dense_points(face)];distances=[shapes[r['male']].distToShape(Part.Vertex(p))[0] for p in points];target=gap*r['clearance_fraction']
  assert points and min(distances)>=target-1e-4,(r['id'],'regional exported clearance',min(distances),target)
  dense.append(dict(interface=r['id'],samples=len(points),minimum_mm=min(distances),target_mm=target))
 footprints=[]
 for r in reg['contacts']:
  if not r['status'].startswith('protected') or not owners.intersection([r['a'],r['b']]):continue
  before=surface_only(nominal[r['a']].Faces[r['face_a']-1].common(nominal[r['b']].Faces[r['face_b']-1]));after=clip(clip(before,shapes[r['a']]),shapes[r['b']]);lost=subtract_surface(before,after) if not after.isNull() else before.copy();core=lost.copy()
  for owner,band in bands:
   if owner in [r['a'],r['b']] and area(core)>1e-5:core=subtract_surface(core,band)
  assert area(core)<1e-5,(r['id'],'exported protected core changed',area(core))
  assert area(before)<1e-5 or area(after)>1e-5,(r['id'],'exported protected contact disappeared')
  footprints.append(dict(interface=r['id'],nominal_mm2=area(before),remaining_mm2=area(after),boundary_retreat_mm2=area(lost),unexplained_loss_mm2=area(core)))
 return dict(regions=dense,protected_footprints=footprints,protected_cores_preserved=True,full_area_preservation_claimed=False)
