import copy,json,unittest
from pathlib import Path
from parameter_rules import validate_parameters,production_parameters
ROOT=Path(__file__).resolve().parents[1]
class Rules(unittest.TestCase):
 def test_current(self):
  for p in ROOT.joinpath('data').glob('*components.json'):
   for s in json.loads(p.read_text()):validate_parameters(s)
 def test_invalid(self):
  base=next(s for s in json.loads((ROOT/'data/components.json').read_text()) if s['id']=='DOU-004')
  for k,v in [('LengthFen',float('nan')),('HeightFen',float('inf')),('MmPerFen',0),('InsetFen',16),('SlotWidthFen',32),('SlotDepthFen',12)]:
   s=copy.deepcopy(base);s['parameters'][k]['value']=v
   with self.subTest(k=k),self.assertRaises(ValueError):validate_parameters(s)
 def test_production(self):
  for g,s in [(0,.1),(1,10),(.2,1)]:production_parameters(g,s)
  for g,s,b in [(-.1,1,0),(1.01,1,0),(.2,.09,0),(.2,10.01,0),(.2,1,.1),(float('nan'),1,0),(.2,float('inf'),0)]:
   with self.subTest(g=g,s=s,b=b),self.assertRaises(ValueError):production_parameters(g,s,b)
if __name__=='__main__':unittest.main()
