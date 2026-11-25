import json,shutil,tempfile,unittest
from pathlib import Path
from production_context import validate_profile,read,context,ROOT

class ContextTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='yingzao-profile-context-');self.root=Path(self.tmp.name);self.ident='ASM-001';shutil.copytree(ROOT/'data',self.root/'data');shutil.copytree(ROOT/'production/ASM-001',self.root/'production/ASM-001')
  for p in read(ROOT/'data/production/interfaces/ASM-001.json')['source_files']:
   target=self.root/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,target)
  self.folder=self.root/'production/ASM-001/profiles/trial015'
 def tearDown(self):self.tmp.cleanup()
 def check(self):return validate_profile(self.ident,self.folder,self.root)
 def test_current_profile_passes(self):self.assertEqual(self.check()['id'],'trial015')
 def test_legacy_metadata_rejected(self):
  p=self.folder/'profile.json';d=read(p);d.pop('context');p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()
 def test_role_change_without_cad_change_rejected(self):
  p=self.root/'data/historic-components.json';d=read(p);d.append(dict(id='SP-001',object_role='relationship_proxy',manufacturing_role='excluded_proxy'));p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()
 def test_manufacturing_flag_change_without_role_change_rejected(self):
  p=self.root/'data/historic-components.json';d=read(p);d.append(dict(id='SP-001',object_role='component_research',manufacturing_role='research_sample_only'));p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()
 def test_interface_and_layout_changes_rejected(self):
  p=self.root/'data/assemblies/ASM-001.json';d=read(p);d['instances'][0]['x']='12345';p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()
 def test_research_hash_change_rejected(self):
  p=self.root/'models/DOU-001/DOU-001.FCStd';p.write_bytes(p.read_bytes()+b'changed')
  with self.assertRaises(AssertionError):self.check()
 def test_registry_change_rejected(self):
  p=self.root/'data/production/interfaces/ASM-001.json';d=read(p);d['version']=99;p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()
 def test_stl_deleted_changed_or_extra_rejected(self):
  p=next((self.folder/'parts').glob('*.stl'));old=p.read_bytes()
  for mode in ['delete','change','extra']:
   if mode=='delete':p.unlink()
   elif mode=='change':p.write_bytes(b'changed')
   else:p.write_bytes(old);(self.folder/'parts/Unexpected.stl').write_bytes(old)
   with self.assertRaises(AssertionError):self.check()
   p.write_bytes(old)
 def test_metadata_gap_change_rejected_against_native_cad(self):
  p=self.folder/'profile.json';d=read(p);d['FitClearanceMm']=.25;p.write_text(json.dumps(d))
  with self.assertRaises(AssertionError):self.check()

if __name__=='__main__':unittest.main()
