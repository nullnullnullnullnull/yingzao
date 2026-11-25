"""Necessary geometric constraints; passing is not historical or print approval."""
import math

def number(value,name):
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError(name+': finite numeric value required')
 return value

def production_parameters(gap,scale,blind=0):
 for name,v,lo,hi in [('FitClearanceMm',gap,0,1),('OutputScaleFactor',scale,.1,10),('BlindDepthAllowanceMm',blind,0,0)]:
  number(v,name)
  if not lo<=v<=hi:raise ValueError(f'{name}: allowed {lo}..{hi}; numeric validity still requires native recomputation')

def validate_parameters(spec):
 p={k:number(v['value'] if isinstance(v,dict) else v,spec.get('id','')+'/'+k) for k,v in spec['parameters'].items()}
 for k,v in p.items():
  # Rear is a signed local origin coordinate in the historic HuaHead family.
  if k!='Rear' and v<=0:raise ValueError(k+': must be positive')
 def require(condition,message):
  if not condition:raise ValueError(spec.get('id','')+': '+message)
 if 'RollCount' in p:require(int(p['RollCount'])==p['RollCount'] and p['RollCount'] in [4,5],'RollCount topology supports 4 or 5 only')
 if spec.get('geometry') in ['dou','lobed']:
  require(p['BottomLength']<=p['Length'] and p['BottomWidth']<=p['Width'],'bottom exceeds upper outline')
  require(p['Slot']<min(p['Length'],p['Width']),'slot removes all ears')
  require(p['Shoulder']+p['Ear']<p['Height'],'slot cuts into sloping base')
 if spec.get('kind')=='dou' and 'InsetFen' in p:
  require(2*p['InsetFen']<min(p['LengthFen'],p['WidthFen']),'bottom inset collapses base')
  require(p['SlotWidthFen']<min(p['LengthFen'],p['WidthFen']),'slot removes all ears')
  require(p['SlopeHeightFen']+p['SlotDepthFen']<p['HeightFen'],'slot cuts into sloping base')
 if spec.get('geometry')=='gong':
  require(p['Drop']<p['TipHeight']<=p['Height'],'gong drop / tip / height ordering')
  require(2*p['Roll']<p['Length'],'rolls overlap')
 if spec.get('geometry')=='ang' and {'Rear','Seat','Front','Tip','Height'}<=p.keys():
  require(p['Rear']>0 and 0<=p['Seat']<p['Front'],'ang rear/seat/front ordering')
  require(p['Tip']<=p['Height'],'ang tip exceeds stock')
 if {'Rear','Front','Length'}<=p.keys():require(abs(p['Length']-p['Rear']-p['Front'])<1e-6,'Length must equal Rear + Front')
 if 'LobeInsetRatio' in spec.get('shape_controls',{}):
  v=number(spec['shape_controls']['LobeInsetRatio']['value'],'LobeInsetRatio');require(0<=v<.5,'lobe inset outside supported necessary range')
 return p
