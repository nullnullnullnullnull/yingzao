"""Regression: touching solids, edge-only contacts and equal-area moved seats."""
import unittest
from build_models import App,Part
from envelope_contacts import metrics,groups,compare

class ContactTests(unittest.TestCase):
 def test_shared_face_is_connected_without_solid_overlap(self):
  a=Part.makeBox(10,10,10);b=Part.makeBox(10,10,10,App.Vector(0,0,10))
  self.assertAlmostEqual(a.common(b).Volume,0)
  self.assertAlmostEqual(metrics(a,b)['bearing_area_mm2'],100)
  components,edges=groups({'a':a,'b':b});self.assertEqual(components,[['a','b']]);self.assertEqual(len(edges),1)
 def test_edge_point_and_gap_are_disconnected(self):
  a=Part.makeBox(10,10,10)
  for p in [(10,10,0),(10,10,10),(0,0,10.01)]:
   b=Part.makeBox(10,10,10,App.Vector(*p));self.assertEqual(metrics(a,b)['area_mm2'],0);self.assertEqual(len(groups({'a':a,'b':b})[0]),2)
 def test_lateral_contact_is_not_bearing(self):
  a=Part.makeBox(10,10,10);b=Part.makeBox(10,10,10,App.Vector(10,0,0));self.assertAlmostEqual(metrics(a,b)['area_mm2'],100);self.assertEqual(metrics(a,b)['bearing_area_mm2'],0)
 def test_equal_area_shift_loses_contact_footprint(self):
  peer=Part.makeBox(20,10,10);old=Part.makeBox(10,10,10,App.Vector(0,0,10));shift=Part.makeBox(10,10,10,App.Vector(5,0,10));r=compare(old,shift,peer)
  self.assertAlmostEqual(r['old_contact_area_mm2'],r['new_contact_area_mm2']);self.assertAlmostEqual(r['lost_bearing_footprint_mm2'],50);self.assertFalse(r['bearing_footprint_preserved'])
 def test_multiple_adjacent_patches_preserve_complete_seat(self):
  peer=Part.makeCompound([Part.makeBox(5,10,10),Part.makeBox(5,10,10,App.Vector(5,0,0))]);seat=Part.makeBox(10,10,10,App.Vector(0,0,10));r=compare(seat,seat,peer);self.assertAlmostEqual(r['old_contact_area_mm2'],100);self.assertTrue(r['bearing_footprint_preserved'])
 def test_complete_separation_is_reported(self):
  peer=Part.makeBox(10,10,10);old=Part.makeBox(10,10,10,App.Vector(0,0,10));new=Part.makeBox(10,10,10,App.Vector(0,0,11));r=compare(old,new,peer);self.assertTrue(r['contact_lost']);self.assertAlmostEqual(r['lost_bearing_footprint_mm2'],100)
if __name__=='__main__':unittest.main()
