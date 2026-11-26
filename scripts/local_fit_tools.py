"""Native version-bound local cutters for tiny, non-convex mating regions."""
from build_models import App

def rounded_patch(doc,group,patch_object,nominal,r):
 """Native exact planar buffer: face prism + edge strips + vertex cylinders.

Every patch point has at least depth clearance in the cut owner; planar growth
is rounded and bounded by depth, avoiding affine scaling of acute triangles.
"""
 import math
 patch=patch_object.Shape;assert all(type(e.Curve).__name__=='Line' for e in patch.Edges),'Curved patch needs explicit tool'
 assert abs(r['normal'][1])>.999999,'Current audited nodes use global-Y mating walls'
 depth=f'(PrintProfile.FitClearanceMm*{r["clearance_fraction"]})';size=f'(PrintProfile.FitClearanceMm==0 ? PrintProfile.ToolOutwardMm*20 : 2*{depth})';radius=f'(PrintProfile.FitClearanceMm==0 ? PrintProfile.ToolOutwardMm*10 : {depth})'
 far=nominal.BoundBox.YMax+100;plane=patch.BoundBox.YMin
 offset=f'(PrintProfile.FitClearanceMm==0 ? {far-plane}*PrintProfile.OutputScaleFactor : -{depth})'
 prism=doc.addObject('Part::Extrusion','BufferedCore_'+r['id']);prism.Base=patch_object;prism.DirMode='Custom';prism.Dir=App.Vector(0,1,0);prism.Solid=True;prism.setExpression('LengthFwd',size);prism.setExpression('Placement.Base.y',offset);group.addObject(prism);tools=[prism]
 vertices={}
 for ni,e in enumerate(patch.Edges):
  p,q=[v.Point for v in e.Vertexes];delta=q-p;length=delta.Length;u=delta/length;v=App.Vector(-u.z,0,u.x)
  o=doc.addObject('Part::Box',f'BufferEdge_{r["id"]}_{ni}');o.Placement.Rotation=App.Rotation(App.Vector(0,1,0),-math.degrees(math.atan2(u.z,u.x)));group.addObject(o)
  o.setExpression('Length',f'{length}*PrintProfile.OutputScaleFactor');o.setExpression('Width',size);o.setExpression('Height',f'2*{radius}')
  o.setExpression('Placement.Base.x',f'{p.x}*PrintProfile.OutputScaleFactor-{v.x}*{radius}')
  o.setExpression('Placement.Base.z',f'{p.z}*PrintProfile.OutputScaleFactor-{v.z}*{radius}')
  o.setExpression('Placement.Base.y',f'{p.y}*PrintProfile.OutputScaleFactor+{offset}');tools.append(o)
  for point in [p,q]:vertices[tuple(round(x,9) for x in point)]=point
 for ni,p in enumerate(vertices.values()):
  o=doc.addObject('Part::Cylinder',f'BufferVertex_{r["id"]}_{ni}');o.Placement.Rotation=App.Rotation(App.Vector(0,0,1),App.Vector(0,1,0));group.addObject(o);o.setExpression('Radius',radius);o.setExpression('Height',size)
  for ax in 'xz':o.setExpression('Placement.Base.'+ax,f'{getattr(p,ax)}*PrintProfile.OutputScaleFactor')
  o.setExpression('Placement.Base.y',f'{p.y}*PrintProfile.OutputScaleFactor+{offset}');tools.append(o)
 tool=doc.addObject('Part::MultiFuse','BufferedTool_'+r['id']);tool.Shapes=tools;tool.Refine=True;group.addObject(tool);doc.recompute();return tool
