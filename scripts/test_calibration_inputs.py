"""Physical claims cannot pass with blank, conflicting or partial measurements."""
import csv,json,tempfile,shutil,unittest
from pathlib import Path
import validate_calibration_inputs as gate
REAL=gate.ROOT
class Calibration(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();gate.ROOT=Path(self.temp.name)
  for rel in ['data/production/process.json','data/production/measurements.csv','production/calibration/index.json']:
   target=gate.ROOT/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(REAL/rel,target)
 def tearDown(self):gate.ROOT=REAL;self.temp.cleanup()
 def process(self,**kw):
  p=gate.ROOT/'data/production/process.json';x=json.loads(p.read_text());x.update(kw);p.write_text(json.dumps(x))
 def rows(self,transform):
  p=gate.ROOT/'data/production/measurements.csv'
  with p.open() as f:r=csv.DictReader(f);names=r.fieldnames;rows=list(r)
  transform(rows)
  with p.open('w') as f:w=csv.DictWriter(f,fieldnames=names);w.writeheader();w.writerows(rows)
 def test_blank(self):
  self.assertEqual(gate.validate()['completed_rows'],0)
  with self.assertRaises(ValueError):gate.validate(True)
 def test_false_print_claim(self):
  self.process(printed=True)
  with self.assertRaises(ValueError):gate.validate()
 def test_false_calibration_claim(self):
  self.process(calibrated=True)
  with self.assertRaises(ValueError):gate.validate()
 def test_conflicting_gap(self):
  self.rows(lambda rows:rows[0].update(nominal_total_gap_mm='0.99'))
  with self.assertRaises(ValueError):gate.validate()
 def test_invalid_measurement(self):
  self.rows(lambda rows:rows[0].update(male_measured_mm='NaN'))
  with self.assertRaises(ValueError):gate.validate()
 def test_duplicate_repeat(self):
  self.rows(lambda rows:rows.append(dict(rows[0])))
  with self.assertRaises(ValueError):gate.validate()
 def test_completed_fixture_inputs_still_not_approval(self):
  # These are isolated artificial records, never persisted as real measurements.
  self.process(printer='fixture',material='fixture',extrusion_width_mm=.45)
  def fill(rows):
   for r in rows:r.update(printer='fixture',material='fixture',orientation='fixture',male_measured_mm='1',female_measured_mm='1.1',insertion_observation='fixture',retention_observation='fixture')
  self.rows(fill);x=gate.validate(True);self.assertEqual(x['completed_rows'],48);self.assertFalse(x['calibration_approved'])
  self.rows(lambda rows:rows[0].update(printer='different-printer'))
  with self.assertRaises(ValueError):gate.validate(True)
if __name__=='__main__':unittest.main()
