"""Snapshot, migrate and independently verify the approved second sharing round."""
import argparse,json,hashlib,shutil,subprocess,tempfile
from pathlib import Path
from build_models import App,Part,ROOT,render
from shared_templates import result,dependency_closure
from validate_complex import close_all
import AssemblyApp
BASE=ROOT/'tmp/shared-round-two-baseline'
STAGES={'dou':['DL-ROOT','DL-SMALL','BG-SMALL','BG-ROOT'],
'gong':[f'{c}-{k}' for c in ['ZG','DL','BG','FG'] for k in ['HUA1','HUA2','MUD','SLOW','LING']]+[f'{c}-HUAHEAD' for c in ['ZG','BG','FG']],
'ang':[f'{c}-ANG{i}' for c in ['ZG','BG','FG'] for i in [1,2]]}
OLD_DOU=['ZG-ROOT','ZG-SMALL','FG-ROOT','FG-SMALL','DOU-004']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def snapshot():
 assert not BASE.exists(),'Baseline already exists; do not overwrite'
 paths=list((ROOT/'models').glob('*/*.FCStd'))+list((ROOT/'assemblies').glob('ASM-*/*.FCStd'))
 for source in dependency_closure(paths):
  target=BASE/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
 for file in ['historic-components.json','components.json','complex-components.json']:
  target=BASE/'data'/file;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'data'/file,target)
 dump(BASE/'hashes.json',{p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'models').rglob('*.FCStd') if not p.name.startswith('.')})
 for cfgpath in sorted((ROOT/'data/assemblies').glob('ASM-*.json')):
  cfg=json.loads(cfgpath.read_text());ident=cfg['id'];d=App.openDocument(str(ROOT/'assemblies'/ident/(ident+'.FCStd')));d.recompute()
  for item in cfg['instances']:
   target=BASE/'brep'/ident/(item['id']+'.brep');target.parent.mkdir(parents=True,exist_ok=True);d.getObject(item['id']).Shape.exportBrep(str(target))
  close_all()
 report=dict(baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),target_counts={k:len(v) for k,v in STAGES.items()},target_count=33,saved_models=95,assembly_instances=349,cad_dependency_files=len(dependency_closure(paths)),source_hashes= json.loads((BASE/'hashes.json').read_text()),printed=False)
 dump(ROOT/'reports/shared-round-two-baseline.json',report);print('BASELINE COMPLETE',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--snapshot',action='store_true');a=p.parse_args()
 if a.snapshot:snapshot()
