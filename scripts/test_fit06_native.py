"""Native repair contracts: policy replay, one cutter, rounded buffer, protection."""
import copy,json,tempfile,unittest
from pathlib import Path
from build_models import App,Part
from build_production import apply_compensation
from validate_complex import close_all
from repair_fit06 import extra_checks
from regional_fit_checks import validate as exported_region_checks
import register_production as register

class Policy(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.original=register.OUT;register.OUT=Path(self.temp.name)
  self.reg=dict(assembly='ASM-006',source_files={'source.FCStd':'abc'},contacts=[dict(id='J0087',a='HuaHead',b='Ang1',face_a=5,face_b=21,male=None,female=None,candidate_male='HuaHead',candidate_female='Ang1',male_face=5,female_face=21,normal=[0,1,0],clearance_fraction=1,status='pending_native_boolean_limit')])
  self.policy=dict(disabled_males={'ASM-006':{}},regional_source_files={'ASM-006':self.reg['source_files']},interface_overrides={'ASM-006':{'J0087':dict(method='rounded_patch',machining_part='Ang1',reason='fixture')}})
 def tearDown(self):register.OUT=self.original;self.temp.cleanup()
 def apply(self):
  (register.OUT/'policy.json').write_text(json.dumps(self.policy));return register.apply_policy(copy.deepcopy(self.reg))
 def test_replay(self):
  result=self.apply();again=register.apply_policy(copy.deepcopy(result));self.assertEqual(result,again);r=result['contacts'][0];self.assertEqual(r['male'],'Ang1');self.assertEqual(r['normal'],[0,-1,0]);self.assertEqual(r['male_face'],21);self.assertEqual(r['automatic_assignment']['male'],'HuaHead');self.assertEqual(r['clearance_fraction'],1)
 def test_remove_override_restores_automatic(self):
  result=self.apply();self.policy['interface_overrides']['ASM-006']={};(register.OUT/'policy.json').write_text(json.dumps(self.policy));r=register.apply_policy(result)['contacts'][0];self.assertEqual(r['male'],'HuaHead');self.assertNotIn('compensation_method',r);self.assertEqual(r['normal'],[0,1,0])
 def test_changed_source(self):
  self.reg['source_files']={'source.FCStd':'changed'}
  with self.assertRaises(AssertionError):self.apply()
 def test_unknown_interface(self):
  self.policy['interface_overrides']['ASM-006']['bad']=self.policy['interface_overrides']['ASM-006'].pop('J0087')
  with self.assertRaises(AssertionError):self.apply()
 def test_protected_contact_rejected(self):
  self.reg['contacts'][0].update(candidate_male=None,candidate_female=None,status='protected_bearing_or_inclined_seat')
  with self.assertRaises(AssertionError):self.apply()
 def test_other_owner(self):
  self.policy['interface_overrides']['ASM-006']['J0087']['machining_part']='other'
  with self.assertRaises(AssertionError):self.apply()
 def test_unknown_method(self):
  self.policy['interface_overrides']['ASM-006']['J0087']['method']='discard_small_solids'
  with self.assertRaises(AssertionError):self.apply()
 def test_retained_disabling(self):
  self.policy['disabled_males']['ASM-006']['Ang1']='still blocked';r=self.apply()['contacts'][0];self.assertIsNone(r['male']);self.assertEqual(r['status'],'pending_native_boolean_limit')

def fixture(method):
 d=App.newDocument('FitFixture');p=d.addObject('App::FeaturePython','PrintProfile')
 for k,v in dict(FitClearanceMm=0.,OutputScaleFactor=1.,EdgeReliefFactor=.5,ToolOutwardMm=.01).items():p.addProperty('App::PropertyFloat',k);setattr(p,k,v)
 refs={}
 for name,y,z in [('Male',0,0),('Female',10,0),('Press',0,10)]:
  o=d.addObject('Part::Box','Nominal_'+name)
  for key in ['Length','Width','Height']:o.setExpression(key,'10*PrintProfile.OutputScaleFactor')
  o.setExpression('Placement.Base.y',f'{y}*PrintProfile.OutputScaleFactor');o.setExpression('Placement.Base.z',f'{z}*PrintProfile.OutputScaleFactor');refs[name]=o
 d.recompute()
 def index(name,n):return next(i for i,f in enumerate(refs[name].Shape.Faces,1) if f.normalAt(0,0).dot(App.Vector(*n))>.99)
 r=dict(id='J1',a='Male',b='Female',male='Male',female='Female',male_face=index('Male',(0,1,0)),female_face=index('Female',(0,-1,0)),normal=[0,1,0],clearance_fraction=1,sample=[5,10,5],status='supported_planar_transverse_wall',compensation_method=method)
 r.update(face_a=r['male_face'],face_b=r['female_face']);bearing=dict(id='B1',male=None,female=None,a='Male',b='Press',face_a=index('Male',(0,0,1)),face_b=index('Press',(0,0,-1)),status='protected_bearing_or_inclined_seat')
 reg=dict(instances=[dict(id=k) for k in refs],contacts=[r,bearing]);g=d.addObject('App::DocumentObjectGroup','Compensation');finals=dict(refs);apply_compensation(d,g,refs,finals,[r]);return d,refs,finals,reg

class Native(unittest.TestCase):
 def tearDown(self):close_all()
 def test_single_cutter(self):
  d,refs,finals,reg=fixture('face_affine');self.assertIsNone(d.getObject('CombinedTools_Male'));d.PrintProfile.FitClearanceMm=.2;d.recompute();self.assertTrue(finals['Male'].Shape.isValid());self.assertAlmostEqual(finals['Male'].Shape.Volume,980,places=5)
 def test_rounded_reversal_and_save(self):
  d,refs,finals,reg=fixture('rounded_patch')
  for gap,scale in [(.3,.5),(0,2),(.15,1),(.2,2),(0,.5)]:
   d.PrintProfile.FitClearanceMm=gap;d.PrintProfile.OutputScaleFactor=scale;d.recompute();self.assertFalse([o.Name for o in d.Objects if 'Invalid' in o.State or 'Error' in o.State]);s=finals['Male'].Shape;self.assertEqual(len(s.Solids),1);self.assertAlmostEqual(s.Volume,100*scale*scale*(10*scale-gap),places=4);self.assertTrue(exported_region_checks(d,finals,reg,gap,scale)['protected_cores_preserved'])
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'fixture.FCStd';d.saveAs(str(path));close_all();d=App.openDocument(str(path));d.recompute();self.assertTrue(d.Fit_Male.Shape.isValid());self.assertAlmostEqual(d.Fit_Male.Shape.Volume,125,places=4)
 def test_footprint_negative(self):
  d,refs,finals,reg=fixture('rounded_patch');d.PrintProfile.FitClearanceMm=.2;d.recompute();old={k:o.Shape.copy() for k,o in refs.items()};extra_checks(d,finals,reg,old,['J1'],.2,1)
  tool=d.addObject('Part::Box','BadBearingCut');tool.Length=2;tool.Width=2;tool.Height=2;tool.Placement.Base=App.Vector(4,4,9);cut=d.addObject('Part::Cut','BadFit');cut.Base=finals['Male'];cut.Tool=tool;d.recompute();finals['Male']=cut
  with self.assertRaisesRegex(AssertionError,'outside compensation band'):extra_checks(d,finals,reg,old,['J1'],.2,1)
  with self.assertRaisesRegex(AssertionError,'exported protected core changed'):exported_region_checks(d,finals,reg,.2,1)
if __name__=='__main__':unittest.main()
