"""Rejections must leave current metadata untouched; card notes survive refresh."""
import copy,json,shutil,tempfile,unittest
from pathlib import Path
import prepare_historic as init
from component_cards import BEGIN,END,plan_card,refresh,write_card
from workflow_metadata import validate_historic,reject_completed_migration,WorkflowError
ROOT=Path(__file__).resolve().parents[1]

class WorkflowTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='yingzao-workflow-test-');self.root=Path(self.temp.name);shutil.copytree(ROOT/'data',self.root/'data');self.specs=json.loads((self.root/'data/historic-components.json').read_text())
 def tearDown(self):self.temp.cleanup()
 def test_initializer_without_destination_cannot_write(self):
  with self.assertRaises(ValueError):init.main()
 def test_initializer_refuses_project_and_managed_subdirectories(self):
  before=(ROOT/'data/historic-components.json').read_bytes()
  for target in [ROOT,ROOT/'data/unused-new-directory',ROOT/'models/unused-new-directory']:
   with self.assertRaises(ValueError):init.main(target)
  self.assertEqual(before,(ROOT/'data/historic-components.json').read_bytes())
 def test_initializer_is_explicit_isolated_and_never_replaces_existing(self):
  target=self.root/'new-draft';init.main(target);registry=target/'data/historic-components.json';before=registry.read_bytes();self.assertEqual(len(json.loads(before)),53);self.assertIn('不是当前项目权威数据',(target/'README.md').read_text())
  with self.assertRaises(ValueError):init.main(target)
  self.assertEqual(before,registry.read_bytes());self.assertFalse((target/'models').exists())
 def test_initializer_refuses_existing_empty_directory_and_symlink(self):
  with self.assertRaises(ValueError):init.main(self.root)
  link=self.root/'link';link.symlink_to(self.root/'new-destination')
  with self.assertRaises(ValueError):init.main(link)
 def test_lost_shared_metadata_rejected(self):
  for key in ['shared_template','version']:
   broken=copy.deepcopy(self.specs);broken[0].pop(key,None);(self.root/'data/historic-components.json').write_text(json.dumps(broken))
   with self.assertRaises(WorkflowError):validate_historic(self.root)
 def test_lost_role_metadata_rejected(self):
  next(s for s in self.specs if s['id']=='BG-SUPPORT').pop('object_role');(self.root/'data/historic-components.json').write_text(json.dumps(self.specs))
  with self.assertRaises(WorkflowError):validate_historic(self.root)
 def test_repeated_migrations_rejected_even_if_component_metadata_was_lost(self):
  for version in [1,2]:
   with self.assertRaises(WorkflowError):reject_completed_migration(self.root,[],version)
 def test_cards_show_current_classification_and_family(self):
  self.assertEqual(refresh(self.root),55)
  for s in self.specs:
   text=(self.root/'models'/s['id']/'README.md').read_text();self.assertIn('资产类别：'+s['asset_class'],text)
   for a in s['assumptions']:self.assertIn(a,text)
   if s.get('shared_template'):self.assertIn(s['shared_template']['id'],text);self.assertIn('Tracking',text)
   if s.get('object_role'):self.assertIn(s['object_role'],text)
 def test_local_notes_remain_byte_exact_and_generated_values_update(self):
  s=self.specs[0];write_card(s,self.root);p=self.root/'models'/s['id']/'README.md';p.write_text('人工前言\n'+p.read_text()+'\n人工补记：尺寸争议仍待核。\n');before,tail=p.read_text().split(BEGIN);_,after=tail.split(END)
  changed=copy.deepcopy(s);changed['parameters']['Length']['value']+=7;write_card(changed,self.root);new_before,new_tail=p.read_text().split(BEGIN);_,new_after=new_tail.split(END);self.assertEqual((before,after),(new_before,new_after));self.assertIn(str(changed['parameters']['Length']['value']),p.read_text());self.assertEqual(p.read_text(),plan_card(changed,self.root))
 def test_legacy_card_requires_explicit_conversion_and_preserves_supplement(self):
  s=self.specs[0];p=self.root/'models'/s['id']/'README.md';p.parent.mkdir(parents=True);p.write_text('# 旧卡\n\n## 现场补记\n实测差异待核，不删除。\n')
  with self.assertRaises(ValueError):write_card(s,self.root)
  write_card(s,self.root,True);self.assertIn('实测差异待核，不删除。',p.read_text());self.assertIn('历史迁移补记',p.read_text())
 def test_batch_preflight_does_not_partially_write_cards(self):
  s=self.specs[-1];p=self.root/'models'/s['id']/'README.md';p.parent.mkdir(parents=True);p.write_text(BEGIN+' broken')
  with self.assertRaises(ValueError):refresh(self.root)
  self.assertEqual(list((self.root/'models').glob('*/README.md')),[p])
 def test_refresh_is_idempotent_and_does_not_write_registry(self):
  registry=self.root/'data/historic-components.json';before=registry.read_bytes();refresh(self.root);cards={p:p.read_bytes() for p in (self.root/'models').glob('*/README.md')};refresh(self.root);self.assertEqual(before,registry.read_bytes());self.assertTrue(all(p.read_bytes()==v for p,v in cards.items()))

if __name__=='__main__':unittest.main()
