"""Validate completed measurements without treating empty templates as results."""
import argparse,csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def validate(require_measured=False):
 process=json.loads((ROOT/'data/production/process.json').read_text());index={r['id']:r for r in json.loads((ROOT/'production/calibration/index.json').read_text())['fixtures']};seen=set();complete=0
 with (ROOT/'data/production/measurements.csv').open() as f:rows=list(csv.DictReader(f))
 for r in rows:
  if r['fixture_id'] not in index:raise ValueError('Unknown fixture')
  key=(r['fixture_id'],r['repeat'])
  if key in seen:raise ValueError('Duplicate repeat')
  seen.add(key)
  if float(r['nominal_total_gap_mm'])!=index[r['fixture_id']]['gap_mm']:raise ValueError('Nominal gap changed')
  for k in ['nozzle_mm','layer_mm','male_measured_mm','female_measured_mm']:
   if r[k] and (not math.isfinite(float(r[k])) or float(r[k])<=0):raise ValueError('Invalid '+k)
  required=['printer','material','orientation','male_measured_mm','female_measured_mm','insertion_observation','retention_observation']
  if all(r[k].strip() for k in required):complete+=1
 if process.get('printed') and complete==0:raise ValueError('Process cannot be marked printed without measurements')
 if require_measured or process.get('calibrated'):
  width=process.get('extrusion_width_mm')
  if isinstance(width,bool) or not isinstance(width,(int,float)) or not math.isfinite(width) or width<=0:raise ValueError('Calibration blocked: actual extrusion width required')
  if not process.get('printer') or not process.get('material') or complete!=len(rows) or len(rows)<len(index)*3:raise ValueError('Calibration blocked: device/material and three completed repeats per fixture required')
  if any(sum(r['fixture_id']==k for r in rows)<3 for k in index):raise ValueError('Missing fixture repeats')
  for r in rows:
   if r['printer']!=process['printer'] or r['material']!=process['material']:raise ValueError('Measurements belong to another printer/material')
   if abs(float(r['nozzle_mm'])-process['nozzle_diameter_mm'])>1e-9 or abs(float(r['layer_mm'])-process['layer_height_mm'])>1e-9:raise ValueError('Measurements use another nozzle/layer profile')
 return dict(rows=len(rows),completed_rows=complete,printed=complete>0,calibration_approved=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--require-measured',action='store_true');a=p.parse_args();print(json.dumps(validate(a.require_measured)))
