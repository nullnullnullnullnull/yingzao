"""Native, individually registered bracket candidates for the two building studies.

Reuses the historic case dimensions and the rolled gong/lofted dou construction
principles. No existing shared source or production geometry is modified.
Hidden slots, rolled profiles and inferred assembly seats are D-grade candidates.
"""
import math
from build_models import App,profile

def build_brackets(b):
 p=b.p;doc=b.doc;zg=b.zg
 # Every formula is in physical mm; only the final native geometry is scaled.
 def addparam(key,formula):
  p.addProperty('App::PropertyFloat',key,'BracketDerived');p.setExpression(key,b.formula(formula));p.setEditorMode(key,1)
 for k,e in {
  'RootHeight':'0.9*Module' if zg else '310*Module/360',
  'RootSeat':'0.54*Module' if zg else '190*Module/360',
  'RootLength':'1.45*Module' if zg else '520*Module/360',
  'RootWidth':'1.4*Module' if zg else '500*Module/360',
  'SmallHeight':'0.5*Module', 'SmallLength':'0.8*Module' if zg else '280*Module/360',
  'SmallWidth':'0.75*Module' if zg else '260*Module/360',
  'JumpOne':'Reach*1.3/4.5' if zg else 'Reach/2',
  'JumpTwo':'Reach/2' if zg else 'Reach',
  'JumpThree':'Reach*3.5/4.5' if zg else 'Reach',
  'InnerReach':'DepthEnd/2' if zg else 'Reach',
  'TopLingZ':'RootSeat+3*Module' if zg else 'RootSeat+2*Module',
  'TiBase':'TopLingZ+Module',
  'TiHeight':'SeatZ-ColumnHeight-TiBase',
  'MudLength':'3.15*Module' if zg else '1040*Module/360',
  'SlowLength':'5.05*Module' if zg else '1740*Module/360',
  'LingLength':'2.8*Module' if zg else '1040*Module/360',
 }.items():addparam(k,e)
 doc.recompute();assert p.TiHeight>30
 b.bracket_recipe=dict(parameters={k:dict(value=getattr(p,k),unit='mm',formula=dict((n.lstrip('.'),v) for n,v in p.ExpressionEngine).get(k),grade='B' if zg and k in ['RootHeight','RootLength','RootWidth','SmallHeight','SmallLength','SmallWidth','MudLength','SlowLength','LingLength'] else 'D',source='ZG-2024 表2–4/§5' if zg else 'DL-2023 图8–9及案例DL研究假设',validity='仅默认候选及报告中的参数扰动；非通用历史范围') for k in ['RootHeight','RootSeat','RootLength','RootWidth','SmallHeight','SmallLength','SmallWidth','JumpOne','JumpTwo','JumpThree','InnerReach','TopLingZ','TiBase','TiHeight','MudLength','SlowLength','LingLength']},intentionalVoid='一跳/三跳偷心不加横栱；扶壁隐刻不叠加独立整根慢栱',interOffset='补间坐斗在最低连续枋上；错层关系有据、精确层高/槽为D级',sharedGeometry='同文档原生参数族内部链接；不修改既有共享源或生产件')
 b.bracket_parts={};b.bracket_seats=[];b.bracket_checks=[];b.fang_runs=[]
 cache={}
 def recipe(o,kind,dimensions):
  o.addProperty('App::PropertyString','GeometryRecipe','Evidence');o.GeometryRecipe=__import__('json').dumps(dict(family=kind,dimensions=dimensions,grade='D',note='复用既有案例形制原则及独立尺寸；详细轮廓/槽/层位非实测'),ensure_ascii=False);return o
 def native_profile(tag,points,width):
  sk=profile(doc,tag+'_Profile',[(b.formula(x).replace('Params.','P.'),b.formula(y).replace('Params.','P.')) for x,y in points],vertical=True)
  b.set(sk,'Placement.Base.y',f'({width})/2');b.construction.addObject(sk)
  o=doc.addObject('Part::Extrusion',tag+'_Stock');o.Base=sk;o.DirMode='Normal';o.Solid=True;b.set(o,'LengthFwd',width);b.construction.addObject(o);return o
 def gong(tag,front,rear,height='Module',tip='MaterialHeight'):
  key=('gong',front,rear,height,tip)
  if key in cache:return cache[key]
  # Shape family follows existing historic rolled-gong construction. Curves D.
  roll=f'({front})/10'
  pts=[(f'-({rear})',f'0.32*({tip})'),(f'-({rear})+({roll})','0'),(f'({front})-({roll})','0'),(front,f'0.32*({tip})'),(front,tip),('MaterialWidth/2',tip),('MaterialWidth/2',height),('-MaterialWidth/2',height),('-MaterialWidth/2',tip),(f'-({rear})',tip)]
  if height==tip:pts=pts[:5]+[(f'-({rear})',tip)]
  o=native_profile(tag,pts,'MaterialWidth');recipe(o,'rolled_gong',dict(front=front,rear=rear,height=height,tip=tip,width='MaterialWidth'));cache[key]=o;return o
 def timber(tag,length,width,height):
  key=('box',length,width,height)
  if key not in cache:cache[key]=recipe(b.raw_box(tag,length,width,height,f'-({length})/2',f'-({width})/2','0'),'timber',dict(length=length,width=width,height=height))
  return cache[key]
 def dou(tag,root=False,seat='Module-MaterialHeight',smallroot=False):
  dims=('RootLength','RootWidth','RootHeight','RootSeat') if root else ('SmallLength','SmallWidth','SmallHeight',seat)
  key=('dou',*dims)
  if key in cache:return cache[key]
  length,width,height,floor=dims
  sections=[]
  for j,(factor,z) in enumerate([('.68','0'),('1',f'0.55*({floor})'),('1',height)]):
   sk=profile(doc,tag+f'_Section{j}',[(b.formula(x).replace('Params.','P.'),b.formula(y).replace('Params.','P.')) for x,y in [(f'-{factor}*({length})/2',f'-{factor}*({width})/2'),(f'{factor}*({length})/2',f'-{factor}*({width})/2'),(f'{factor}*({length})/2',f'{factor}*({width})/2'),(f'-{factor}*({length})/2',f'{factor}*({width})/2')]],z=b.formula(z).replace('Params.','P.'))
   b.construction.addObject(sk);sections.append(sk)
  o=doc.addObject('Part::Loft',tag+'_Loft');o.Sections=sections;o.Solid=True;o.Ruled=True;b.construction.addObject(o)
  for axis in ['X','Y']:
   tool=b.raw_box(tag+'_Slot'+axis,f'({length})+2' if axis=='X' else 'MaterialWidth', 'MaterialWidth' if axis=='X' else f'({width})+2',f'({height})-({floor})+1',f'-({length})/2-1' if axis=='X' else '-MaterialWidth/2','-MaterialWidth/2' if axis=='X' else f'-({width})/2-1',floor)
   cut=doc.addObject('Part::Cut',tag+'_Cut'+axis);cut.Base=o;cut.Tool=tool;cut.Refine=True;b.construction.addObject(cut);o=cut
  recipe(o,'cross_slot_dou',dict(length=length,width=width,height=height,seat=floor));cache[key]=o;return o
 def place(spec,suffix,shape,x='0',y='0',z='0',rotation=0,role='',grade='D',note='',local=None):
  ident=spec['id']+'_'+suffix;angle=spec['angle'];c=round(math.cos(math.radians(angle)),12);s=round(math.sin(math.radians(angle)),12)
  o=doc.addObject('App::Link',ident);o.setLink(shape);o.LinkTransform=True
  b.set(o,'LinkPlacement.Base.x',f'({spec["x"]})+({c})*({x})-({s})*({y})');b.set(o,'LinkPlacement.Base.y',f'({spec["y"]})+({s})*({x})+({c})*({y})');b.set(o,'LinkPlacement.Base.z',f'({spec["z"]})+({z})')
  o.LinkPlacement.Rotation=App.Rotation(App.Vector(0,0,1),angle+rotation)
  b.member(o,ident,role,1,geometry=grade,notes=note or '逐件原生研究候选；斗槽、卷杀、交口、层位及转角适配为D级；与既有单朵共享尺寸依据，不认证历史榫卯。')
  m=b.members[-1];m['geometryRecipe']=__import__('json').loads(shape.GeometryRecipe) if 'GeometryRecipe' in shape.PropertiesList else dict(family='long_ang',grade='D',dimensions=local or {});m.update(bracketId=spec['id'],bracketKind=spec['kind'],componentRole=role,localPlacement=dict(x=x,y=y,z=z,angle=rotation),localGeometry=local or {})
  dims={}
  for key,formula in m['geometryRecipe'].get('dimensions',{}).items():
   try:value=b.eval(formula)
   except (TypeError,ValueError,RuntimeError,NameError):continue
   dims[key]=dict(value=value,formula=formula,unit='mm',grade='D',source='PROJECT / 逐件配方；宏观依据见bracket_recipe',locator='本次研究构形；非逐件实测',status='inferred')
  m['properties']['localDimensions']=dims
  o.PropertiesEvidence=__import__('json').dumps(m['properties'],ensure_ascii=False)
  b.bracket_parts[spec['id']].append(ident);return ident
 def seat(lower,upper,scope):b.bracket_seats.append(dict(lower=lower,upper=upper,scope=scope,grade='D',historical_joint_verified=False))
 # Source-informed continuous column-head fang layers. One member per bay,
 # shared endpoint at columns; no duplicate local slow-gong on top of the fang.
 levels=range(3 if zg else 2)
 def run(axis,fixed,coords,label):
  for k in levels:
   ids=[]
   for i,(a,c) in enumerate(zip(coords,coords[1:])):
    ident=f'FUBI_{label}_L{k}_B{i}';z=f'ColumnHeight+RootSeat+{k}*Module+(Module-MaterialHeight)+MaterialHeight/2'
    aa=[a,fixed,z] if axis=='X' else [fixed,a,z];bb=[c,fixed,z] if axis=='X' else [fixed,c,z]
    b.beam(ident,'连续柱头枋/隐刻慢栱层 · 分段研究候选',1,aa,bb,'MaterialWidth','MaterialHeight',notes='连续扶壁主材，按柱间分段并共享端面；隐刻栱按位置标注，不叠加独立慢栱。层位与交口为D，非原件接缝考证。')
    b.members[-1]['componentRole']='连续柱头枋';ids.append(ident)
   b.fang_runs.append(dict(id=f'{label}_L{k}',members=ids,level=k,axis=axis,physical_bottom=f'ColumnHeight+RootSeat+{k}*Module+(Module-MaterialHeight)',physical_top=f'ColumnHeight+RootSeat+{k+1}*Module'))
 for j in [0,3 if zg else 2]:run('X',b.y(j),[b.x(i) for i in range(4)],'Y'+str(j))
 for i in [0,3]:run('Y',b.x(i),[b.y(j) for j in range(4 if zg else 3)],'X'+str(i))
 if not zg:run('X','0',[b.x(i) for i in range(4)],'INNER')
 for spec in b.bracket_specs:
  ident=spec['id'];kind=spec['kind'];b.bracket_parts[ident]=[]
  inter=zg and kind=='INTER';rootz='RootSeat+Module' if inter else '0'
  rootshape=dou('Family_SmallRoot',seat='Module-MaterialHeight') if inter else dou('Family_Root',root=True)
  root=place(spec,'Root',rootshape,z=rootz,role='补间小坐斗' if inter else '柱头栌斗',local=dict(reusedCase='ZG-ROOT' if zg else 'DL-ROOT',dimensions='独立规格；小坐斗/槽深及配合为D'))
  first='RootSeat+2*Module-MaterialHeight' if inter else 'RootSeat'
  step=f'(TopLingZ-({first}))/2' if inter else 'Module'
  b.bracket_checks.append(dict(id=ident,kind=kind,angle=spec['angle'],anchor=[spec['x'],spec['y'],spec['z']],first_hua=first,step=step,inter_offset_note='高于柱头一跳；具体偏移为D级候选，原文仅给错层关系' if inter else '',intentional_missing_crosses=[1,3] if zg and not inter else [1]))
  branches=[(0,'A','1'),(90,'B','1'),(45,'C','1.4142135623730951')] if kind=='CORNER' else [(0,'A','1'),(180,'B','1')] if kind=='INNER' else [(0,'A','1')]
  for direction,tag,diagonal in branches:
   # A separate direction recipe shares exactly one root; no recursive rotation.
   reach=('Reach/2' if inter else 'Reach')
   inner='InnerReach' if zg and not inter else reach
   j1='JumpOne' if not inter else 'Reach/4';j2='JumpTwo' if not inter else 'Reach/2'
   def xy(x,y='0'):
    c=round(math.cos(math.radians(direction)),12);s=round(math.sin(math.radians(direction)),12)
    return f'{c}*({x})-{s}*({y})',f'{s}*({x})+{c}*({y})'
   def part(suffix,shape,x='0',y='0',z='0',rot=0,role='',local=None):
    xx,yy=xy(x,y);return place(spec,tag+'_'+suffix,shape,xx,yy,z,direction+rot,role,local=local)
   prior=root
   for k,front in enumerate([j1,j2]):
    z=f'({first})+{k}*({step})';f=f'({front})*({diagonal})';rear=f'({inner})*({diagonal})' if k==1 else f'({j1})*({diagonal})'
    o=part('Hua'+str(k+1),gong(f'Family_{kind}_{tag}_Hua{k}',f'({f})+SmallLength*.34',f'({rear})+SmallLength*.34','MaterialHeight' if inter else 'Module'),z=z,role=f'第{k+1}跳华栱 · 卷杀候选')
    seat(prior,o,'栌斗/前跳小斗至华栱；检查槽底与下表面')
    for side in [1,-1]:
     # Short first rear jump, longer second rear reach. Rear end lies on profile.
     px=f if side==1 else f'-({rear})'
     dd=part(f'Dou{k}_{side}',dou('Family_Stack'+kind,seat=f'({step})-MaterialHeight'),x=px,z=f'({z})+MaterialHeight',role='跳头小斗 / 里转小斗')
     seat(o,dd,'华栱端顶至小斗底')
     if side==1:prior=dd
   lingz='TopLingZ';out=f'({reach})*({diagonal})'
   if zg and not inter:
    # Sloping long tails follow a declared D-grade roof contact hypothesis.
    # Noses are level in front of the seat; no invented fixed historical slope.
    for k,(pivot,front) in enumerate([('JumpTwo','JumpThree'),('JumpThree','Reach')]):
     z=f'RootSeat+{k+2}*Module';pv=f'({pivot})*({diagonal})';fr=f'({front})*({diagonal})';rr=f'InnerReach*({diagonal})'
     target='LowerZ-PurlinRadius-ColumnHeight';rise=f'({target})-({z})-MaterialHeight'
     points=[(f'-({rr})',rise),(pv,'0'),(fr,'0'),(fr,'MaterialHeight'),(pv,'MaterialHeight'),(f'-({rr})+MaterialWidth',f'({rise})+MaterialHeight'),(f'-({rr})',f'({rise})+MaterialHeight')]
     shape=native_profile(f'Family_{kind}_{tag}_Ang{k}',points,'MaterialWidth')
     o=part(f'Ang{k+1}',shape,z=z,role=f'第{k+1}下昂 · 全身及后尾候选',local=dict(tailTarget=target,grade='D',note='里跳/下平槫关系有据；逐昂斜率、后尾和转角适配待全图'))
     seat(prior,o,'前级跳头小斗至下昂平座')
     dd=part('AngDou'+str(k),dou('Family_AngDou'),x=fr,z=f'({z})+MaterialHeight',role='昂头小斗');seat(o,dd,'昂头水平段至小斗');prior=dd
    # The lower transfer arm is distinct from the sloping ang.
    o=part('HuaHead',gong('Family_HuaHead','JumpTwo','JumpOne','MaterialHeight','MaterialHeight'),z='RootSeat+2*Module-MaterialHeight/2',role='承昂华头子 · 研究前段')
   # Both the two-jump cross and final ling are retained only at sourced levels.
   positions=[(j2,f'({first})+2*({step})','Cross2')]
   if zg and not inter:positions=[('JumpTwo','RootSeat+2*Module','Cross2'),('Reach','TopLingZ','Ling4')]
   for px,z,suffix in positions:
    cx=f'({px})*({diagonal})';ling=part(suffix,gong('Family_Ling','LingLength/2','LingLength/2','MaterialHeight','MaterialHeight'),x=cx,z=z,rot=90,role='二跳横栱' if suffix=='Cross2' else '第四跳令栱')
    # Paired end blocks support the actual tangential ti stock above them.
    for sy in [-1,1]:
     yy=f'{sy}*(LingLength-SmallWidth*0.68)/2'
     dd=part(suffix+'_EndDou'+str(sy),dou('Family_EndDou'),x=cx,y=yy,z=f'({z})+MaterialHeight',rot=90,role='横栱/令栱端散斗');seat(ling,dd,'横栱端至散斗')
    if suffix in ['Ling4','Cross2'] and (not zg or inter or suffix=='Ling4'):
     ti=part('OuterTi',timber('Family_Ti','LingLength','MaterialWidth','TiHeight'),x=cx,z='TiBase',rot=90,role='外跳替木 · 承檩候选');seat(dd,ti,'散斗槽底至替木')
   # Central stack supports shua/through member and the beam end independently.
   floor=f'({first})+2*({step})'
   cen=part('CenterDou',dou('Family_CenterDou'),z='TopLingZ',role='正心承托斗 · 节点候选')
   shua=part('Shua',timber('Family_Shua',f'({out})+({inner})*({diagonal})','MaterialWidth','MaterialHeight'),x=f'(({out})-({inner})*({diagonal}))/2',z='TopLingZ+(Module-MaterialHeight)',role='耍头及里转横材 · 直方包络');seat(cen,shua,'正心斗至耍头里转横材')
   innerTi=part('InnerTi',timber('Family_InnerTi','MaterialWidth','MaterialWidth','TiHeight'),z='TiBase',role='正心替木 · 主梁端承座候选');seat(shua,innerTi,'里转横材至主梁替木')
  # Local mud/slow gong are represented as profiles of the continuous fang,
  # not as a second overlapping full stock. Paired mud/slow end dou connect it.
  for k in ([] if kind=='CORNER' else range(3 if zg else 2)):
   for sy in [-1,1]:
    px='0';yy=f'{sy}*(MudLength-SmallWidth*.68)/2' if k==0 else f'{sy}*(SlowLength-SmallWidth*.68)/2'
    zz=f'RootSeat+{k+1}*Module'
    place(spec,f'FubiDou{k}_{sy}',dou('Family_FubiDou'),px,yy,zz,90,'扶壁散斗 · 连续枋承托')
 doc.recompute()
