"""CRC/path/source-byte audit of every delivered ZIP, including mesh-only packs."""
import json,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 rows=[]
 for p in sorted((ROOT/'web/generated/files').glob('*.zip')):
  matched=0
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None,p
   assert len(set(z.namelist()))==len(z.namelist()),('duplicate entries',p)
   for info in z.infolist():
    rel=Path(info.filename);assert not rel.is_absolute() and '..' not in rel.parts,(p,rel)
    source=ROOT/rel
    if not source.is_file() and len(rel.parts)==3 and rel.parts[0].startswith('ASM-') and rel.parts[1]=='parts':source=ROOT/'assemblies'/rel
    if source.is_file():assert z.read(info)==source.read_bytes(),('stale source payload',p.name,rel);matched+=1
  rows.append(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source_entries_matched=matched))
 out=dict(archives=rows,total=len(rows),crc_all_passed=True,safe_paths_and_unique_names=True,source_payloads_match=True,native_reopen_reports=['reports/shared-templates-package-validation.json','reports/candidate-package-validation.json','reports/building-package-validation.json'])
 (ROOT/'reports/all-zip-payload-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('ALL ZIP PAYLOADS',len(rows),'CRC/safe paths/source entries',sum(r['source_entries_matched'] for r in rows))
if __name__=='__main__':main()
