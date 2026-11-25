"""File provenance for supplementary audits; no implicit approval of geometry."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def production_inputs(assemblies,root=ROOT):
 root=Path(root);paths=set()
 for ident in assemblies:
  paths.update([f'production/{ident}/{ident}-gap020.FCStd',f'data/production/interfaces/{ident}.json'])
  paths.update(json.loads((root/f'data/production/interfaces/{ident}.json').read_text())['source_files'])
 return {p:digest(root/p) for p in sorted(paths)}
def check_inputs(report,root=ROOT):
 for p,h in report['source_sha256'].items():
  if digest(Path(root)/p)!=h:raise ValueError('Audit stale: '+p)
