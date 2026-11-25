"""Independent exact-dimension checks on saved calibration CAD."""
import json
from pathlib import Path
from build_models import App,Part,ROOT
from validate_complex import close_all
from validate_production import verify_shape
from register_production import dump,assert_research_unchanged
import AssemblyApp,Mesh

def transverse_width(shape,axis,coordinate):
 # A section through the engagement zone, not the full-part bounding box.
 bb=shape.BoundBox;normal=App.Vector(1,0,0) if axis=='X' else App.Vector(0,0,1)
 plane=Part.makePlane(100,100,App.Vector(),normal)
 plane.translate((App.Vector(coordinate,0,0) if axis=='X' else App.Vector(0,0,coordinate))-plane.CenterOfMass)
 lines=shape.section(plane);b=lines.optimalBoundingBox(False);return b.XLength,b.YLength,b.ZLength

def main():
 index=json.loads((ROOT/'production/calibration/index.json').read_text());rows=[]
 for fixture in index['fixtures']:
  d=App.openDocument(str(ROOT/fixture['source']));p=d.PrintProfile;assert abs(p.FitClearanceMm-fixture['gap_mm'])<1e-8;cases=[]
  for factor in [1,.5]:
   p.OutputScaleFactor=factor;d.recompute();male,female=d.Male.Shape,d.Female.Shape
   verify_shape(male,fixture['id']+' Male');verify_shape(female,fixture['id']+' Female')
   gap=fixture['gap_mm'];kind=fixture['kind']
   if kind=='LAP':actual=transverse_width(male,'X',0)[1];expected=8*factor-gap
   elif kind=='PIN':
    sx,sy,_=transverse_width(male,'Z',6*factor);actual=sy;expected=6*factor-gap;assert abs(sx-(4*factor-gap))<1e-5
   else:actual=male.optimalBoundingBox(False).YLength;expected=(10 if kind=='SLOT' else 8)*factor-gap
   assert abs(actual-expected)<1e-5,(fixture['id'],factor,actual,expected)
   assert male.common(female).Volume<1e-5
   cases.append(dict(OutputScaleFactor=factor,total_gap_mm=gap,measured_male_width_mm=actual,expected_male_width_mm=expected))
  if fixture['kind']=='PIN':
   p.OutputScaleFactor=1;p.BlindDepthAllowanceMm=.3;d.recompute();floor=Part.Vertex(App.Vector(0,0,1.7));assert d.Female.Shape.distToShape(floor)[0]<1e-5
   # Male bottom elevation remains 2mm; only hole floor changes.
   assert abs(d.Male.Shape.optimalBoundingBox(False).ZMin-2)<1e-5,(fixture['id'],d.Male.Shape.optimalBoundingBox(False).ZMin,p.OutputScaleFactor)
  close_all();rows.append(dict(id=fixture['id'],cases=cases,blind_depth_independent=fixture['kind']=='PIN',saved_gap_mm=fixture['gap_mm']))
 dump(ROOT/'reports/production/calibration.json',dict(fixtures=rows,original_files_unchanged=assert_research_unchanged(),printed=False,calibrated=False));print('VERIFIED CALIBRATION',len(rows),'fixtures; 32 scale checks; blind depth independent')
if __name__=='__main__':main()
