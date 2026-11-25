"""Synchronize source documentation in generated copies and dependency ZIPs.

Geometry and generated manifests are never repaired here. Run export_web.py
when CAD or registrations change. This only refreshes existing source-backed
Markdown entries after documentation edits during a long CAD export.
"""
from pathlib import Path
import os,zipfile
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'web/generated/files'
def synchronize():
 changed=0
 for target in DEST.rglob('*'):
  if target.suffix == '.md':
   source=ROOT/target.relative_to(DEST)
   if source.is_file() and source.read_bytes()!=target.read_bytes():target.write_bytes(source.read_bytes());changed+=1
 for path in DEST.glob('*.zip'):
  entries=[];dirty=False
  with zipfile.ZipFile(path) as z:
   for info in z.infolist():
    payload=z.read(info);name=Path(info.filename)
    if not name.is_absolute() and '..' not in name.parts and name.suffix == '.md' and (ROOT/name).is_file():
     replacement=(ROOT/name).read_bytes();dirty|=replacement!=payload;payload=replacement
    entries.append((info,payload))
  if dirty:
   temp=path.with_suffix('.refresh-tmp')
   with zipfile.ZipFile(temp,'w') as z:
    for info,payload in entries:z.writestr(info,payload)
   os.replace(temp,path);changed+=1
 print('Synchronized documentation assets:',changed,flush=True)
if __name__=='__main__':synchronize()
