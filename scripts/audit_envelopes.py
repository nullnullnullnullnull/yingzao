"""Freeze the eight unresolved objects and audit their actual machining dependencies."""
import json,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
 parts=[p for p in json.loads((ROOT/'data/historic-components.json').read_text()) if p['id'].endswith(('-SHUA','-SUPPORT'))]
 ids={p['id'] for p in parts};uses={p:[] for p in sorted(ids)};operations=[];contacts=[]
 for f in sorted((ROOT/'data/assemblies').glob('*.json')):
  cfg=json.loads(f.read_text());items={i['id']:i for i in cfg['instances']};selected={k for k,v in items.items() if v['part'] in ids}
  for k in selected:uses[items[k]['part']].append(dict(assembly=cfg['id'],instance=k,placement={p:items[k][p] for p in ['x','y','z','rotation_z']}))
  path=ROOT/'assemblies'/cfg['id']/'machining.json'
  for op in json.loads(path.read_text()).get('operations',[]) if path.exists() else []:
   if op['instance'] in selected or op['partner'] in selected:
    operations.append(dict(assembly=cfg['id'],**op))
    if items[op['partner']]['part'].endswith('-SUPPORT'):raise AssertionError(('proxy cuts another member',cfg['id'],op))
  reg=ROOT/'data/production/interfaces'/f'{cfg["id"]}.json'
  if reg.exists():
   for r in json.loads(reg.read_text())['contacts']:
    if r['a'] in selected or r['b'] in selected:contacts.append(dict(assembly=cfg['id'],**r))
 files={}
 for folder in ['models','assemblies','exports','production']:
  for f in (ROOT/folder).rglob('*'):
   if f.suffix in ['.FCStd','.step','.stl']:files[f.relative_to(ROOT).as_posix()]=hashlib.sha256(f.read_bytes()).hexdigest()
 result=dict(base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),parts=parts,uses=uses,machining=operations,contacts=contacts,proxy_used_as_cutter=False,dl_support_unused=not uses['DL-SUPPORT'],geometry_sha256=files)
 dump(ROOT/'data/envelopes/baseline.json',result)
 print('Frozen',len(parts),'objects;',sum(map(len,uses.values())),'instances;',len(operations),'operations;',len(files),'geometry files')
if __name__=='__main__':main()
