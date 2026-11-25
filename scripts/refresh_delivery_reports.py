"""Refresh source-backed report/script metadata, preserving every CAD/mesh payload.

Does not copy changed data registrations or geometry. Those require native export.
"""
import json,zipfile,hashlib,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'web/generated/files'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def synchronize():
 changed=[]
 for path in DEST.glob('*.zip'):
  with zipfile.ZipFile(path) as z:entries={i.filename:(i,z.read(i)) for i in z.infolist()}
  dirty=False
  for n,(i,payload) in list(entries.items()):
   rel=Path(n);source=ROOT/rel
   if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe package path')
   allowed=(rel.parts[0]=='reports' and rel.suffix=='.json') or (rel.parts[0]=='scripts' and rel.suffix=='.py')
   if allowed and source.is_file():
    value=source.read_bytes();dirty|=value!=payload;entries[n]=(i,value)
  # build_models has a lazy parameter guard; ship its implementation with scripts.
  if 'scripts/build_models.py' in entries and 'scripts/parameter_rules.py' not in entries:
   entries['scripts/parameter_rules.py']=(None,(ROOT/'scripts/parameter_rules.py').read_bytes());dirty=True
  if dirty:
   target=path.with_suffix('.reports-tmp')
   with zipfile.ZipFile(target,'w') as z:
    for n,(info,payload) in entries.items():z.writestr(info or n,payload)
   with zipfile.ZipFile(path) as old,zipfile.ZipFile(target) as new:
    for n in old.namelist():
     if Path(n).suffix.lower() in ['.fcstd','.step','.stl','.png']:assert old.read(n)==new.read(n),('geometry changed',n)
   os.replace(target,path);changed.append(path.name)
 for target in (DEST/'reports').rglob('*.json'):
  source=ROOT/target.relative_to(DEST)
  if source.is_file():target.write_bytes(source.read_bytes())
 # Metadata-only changes alter bundle hashes. Keep building download manifests true.
 p=ROOT/'web/generated/buildings/index.json';data=json.loads(p.read_text())
 for v in data['variants']:
  report=ROOT/'reports/buildings'/(v['id']+'-export.json');r=json.loads(report.read_text());r['bundle_sha256']=sha(ROOT/'web'/v['downloads']['bundle']);report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');v['exportValidation']=r
  (ROOT/'web'/v['downloads']['exportReport']).write_bytes(report.read_bytes())
 p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
 print('Refreshed delivery report/script metadata:',changed)
 return changed
if __name__=='__main__':synchronize()
