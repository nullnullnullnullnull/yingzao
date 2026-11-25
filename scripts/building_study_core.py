"""ZG/DL native FreeCAD studies. Only primitive helpers are reused from FG.

No FG column layout, bracket family, frame recipe or roof recipe is called.
"""
import json,math
from build_models import App,Part,ROOT,profile,expr
import AssemblyApp
from build_buildings import Building,dump
LAYERS=['柱与阑额','分类铺作研究','主梁与明栿','上架与山面构架','檩槫与角梁','椽列','基本门窗','围护示意']
class Study(Building):
 def __init__(self,cfg,v):
  self.config,self.version=cfg,v;self.case=cfg['id'].split('-')[1];self.zg=self.case=='ZG'
  self.doc=App.newDocument(v['id'].replace('-','_'));self.doc.Label=cfg['name']+' · '+v['name']
  self.p=self.doc.addObject('App::FeaturePython','Params')
  for k,p in v['parameters'].items():
   self.p.addProperty('App::PropertyFloat',k,'Historical_mm',p['description']);setattr(self.p,k,p['value'])
  derived={'MmPerFen':'OutputScale','ThicknessFen':'MaterialWidth','HallWidth':'MidBay+2*EndBay','HallDepth':'DepthMid+2*DepthEnd' if self.zg else '2*DepthMid',
           'RoofHalfX':'HallWidth/2+Reach','RoofHalfY':'HallDepth/2+Reach','EaveZ':('ColumnHeight+BracketHeight+PurlinRadius' if self.zg else 'ColumnHeight+BracketHeight-PurlinRadius'),
           'RidgeZ':'EaveZ+RoofRise','SeatZ':'EaveZ-PurlinRadius','MainZ':'EaveZ-PurlinRadius+0.15*BeamHeight',
           'LowerY':'DepthMid/2+DepthEnd/2' if self.zg else 'PurlinOffset',
           'UpperY':'DepthMid/2' if self.zg else 'PurlinOffset',
           'RidgeHalf':'HallWidth/2-EndBay/2+GableOverhang' if self.zg else 'RoofHalfX-RoofHalfY',
           'LowerZ':'EaveZ+RoofRise*(1-LowerY/RoofHalfY)',
           'UpperZ':'EaveZ+RoofRise*(1-UpperY/RoofHalfY)-RoofFold'}
  for k,e in derived.items():
   self.p.addProperty('App::PropertyFloat',k,'Derived');self.p.setExpression(k,self.formula(e));self.p.setEditorMode(k,1)
  for k,val in [('Explode',0),('LayerSpacing',1500)]:self.p.addProperty('App::PropertyFloat',k,'Display');setattr(self.p,k,val)
  for k,val in [('AssetClass','专用模型'),('ModelVersion',v['revision']),('BuildingId',cfg['id']),('VariantId',v['id']),('ResearchScope',cfg['historicalState'])]:
   self.p.addProperty('App::PropertyString',k,'Evidence');setattr(self.p,k,val)
  self.root=self.doc.addObject('Assembly::AssemblyObject','Assembly');self.root.Type='Assembly';self.root.Label=self.doc.Label
  self.groups=[]
  for i,label in enumerate(LAYERS):
   g=self.doc.addObject('App::DocumentObjectGroup',f'Layer{i}');g.Label=label;self.root.addObject(g);self.groups.append(g)
  self.construction=self.doc.addObject('App::DocumentObjectGroup','Construction');self.members=[];self.prototypes={};self.bracket_specs=[]
  self.doc.recompute()
 def member(self,obj,ident,name,layer,geometry='D',sources=None,notes='',gaps=None,parameters=None,connection='D'):
  sources=sources or [self.version['basis']];gaps=gaps or [self.case+'-G01',self.case+'-G02',self.case+'-G03']
  keys=parameters or ({0:['MidBay','EndBay','DepthMid','DepthEnd','ColumnHeight','ColumnRadius','SideLean','RiseAtCorner'],1:['Module','MaterialHeight','MaterialWidth','Reach','BracketHeight'],2:['BeamWidth','BeamHeight','MidBay','DepthMid','DepthEnd'],3:['BeamWidth','BeamHeight','RoofRise','RoofFold'],4:['PurlinRadius','RoofRise','RoofFold','Reach'],5:['RafterRadius','RafterSpacing'],6:['ColumnHeight'],7:['RoofThickness','WallThickness']}[layer])
  properties={k:self.version['parameters'][k] for k in keys}
  evidence=dict(dimensions=properties,outline=dict(grade=geometry,status='inferred' if geometry=='D' else 'documented'),position=dict(grade='C' if layer==0 else 'D',status='inferred'),connection=dict(grade=connection,status='not_acquired',note='未核历史榫卯；交叠不自动消除'))
  note=notes or '按已核类型/图线建立研究候选；重复截面、曲线、定位和接头为本项目补足，非逐件实测。'
  for k,val in [('StableId',ident),('GeometryGrade',geometry),('DimensionGrade','逐属性A转引/B/C/D，见PropertiesEvidence'),('EvidenceSources',' / '.join(sources)),('EvidenceNotes',note),('GapIds',','.join(gaps)),('AssetClass','专用模型'),('PropertiesEvidence',json.dumps(evidence,ensure_ascii=False))]:
   obj.addProperty('App::PropertyString',k,'Evidence');setattr(obj,k,val)
  self.groups[layer].addObject(obj);obj.Label=name
  self.members.append(dict(id=ident,object=obj.Name,name=name,layer=layer,geometryGrade=geometry,dimensionGrade='逐属性A/B/C/D',sources=sources,notes=note,gaps=gaps,properties=evidence))
  return obj
 def x(self,i):return ['-HallWidth/2','-MidBay/2','MidBay/2','HallWidth/2'][i]
 def y(self,j):return ['-HallDepth/2','-DepthMid/2','DepthMid/2','HallDepth/2'][j] if self.zg else ['-DepthMid','0','DepthMid'][j]
 def bracket(self,ident,kind,x,y,z,angle):
  self.bracket_specs.append(dict(id=ident,kind=kind,x=x,y=y,z=z,angle=angle))
 def columns(self):
  count=4 if self.zg else 3
  for j in range(count):
   for i in range(4):
    if self.zg and i not in [0,3] and j not in [0,3]:continue
    x,y=self.x(i),self.y(j);outer=i in [0,3] or j in [0,count-1];corner=i in [0,3] and j in [0,count-1]
    lx='SideLean' if i==0 else '-SideLean' if i==3 else '0';ly='SideLean' if j==0 else '-SideLean' if j==count-1 else '0';birth='RiseAtCorner' if corner else '0'
    column=self.round(f'COL_X{i}_Y{j}','外檐柱' if outer else '分心槽内柱',0,[f'({x})-({lx})',f'({y})-({ly})','0'],[f'({x})+({lx})*10/(ColumnHeight+({birth}))',f'({y})+({ly})*10/(ColumnHeight+({birth}))',f'ColumnHeight+({birth})+10'],'ColumnRadius',top_radius='ColumnRadius-10',geometry='C',notes='以柱头坐标控制梁架；柱脚向外偏移为D级侧脚解释。逐柱生起未取得，默认不统一附加生起；ZG柱高及地面基准缺口另列。')
    meta=self.members.pop();self.construction.addObject(column)
    clip=self.raw_box(f'ColumnClip_{i}_{j}','HallWidth+10000','HallDepth+10000','5000','-HallWidth/2-5000','-HallDepth/2-5000',f'ColumnHeight+({birth})')
    cut=self.doc.addObject('Part::Cut',f'ColumnHead_{i}_{j}');cut.Base=column;cut.Tool=clip;cut.Refine=True
    self.member(cut,meta['id'],meta['name'],0,geometry='C',notes=meta['notes']+'柱头以原生水平截口对齐承斗面；加工解释D。')
    self.members[-1]['columnHeadDatum']=[x,y,f'ColumnHeight+({birth})']
    self.bracket(f'DG_X{i}_Y{j}','CORNER' if corner else 'HEAD' if outer else 'INNER',x,y,f'ColumnHeight+({birth})',((-90 if i==3 else 180) if j==0 else (0 if i==3 else 90)) if corner else -90 if j==0 else 90 if j==count-1 else 180 if i==0 else -90 if not outer else 0)
  for j in [0,count-1]:
   for i in range(3):
    a,b=self.x(i),self.x(i+1);y=self.y(j)
    self.beam(f'FANG_X{i}_Y{j}','阑额',0,[a,y,'ColumnHeight-150'],[b,y,'ColumnHeight-150'],'MaterialWidth','300')
    self.bracket(f'DG_BETWEEN_X{i}_Y{j}','INTER',f'(({a})+({b}))/2',y,'ColumnHeight',-90 if j==0 else 90)
  for i in [0,3]:
   for j in range(count-1):
    x,a,b=self.x(i),self.y(j),self.y(j+1)
    self.beam(f'FANG_Y{j}_X{i}','山面阑额',0,[x,a,'ColumnHeight-150'],[x,b,'ColumnHeight-150'],'MaterialWidth','300')
    self.bracket(f'DG_BETWEEN_Y{j}_X{i}','INTER',x,f'(({a})+({b}))/2','ColumnHeight',180 if i==0 else 0)
  if not self.zg:
   for i in range(3):self.beam(f'INNER_FANG_X{i}','分心槽内额',0,[self.x(i),'0','ColumnHeight-150'],[self.x(i+1),'0','ColumnHeight-150'],'MaterialWidth','300')
 def beam(self,ident,name,layer,a,b,width='BeamWidth',height='BeamHeight',moon_span=None,**meta):
  raw=super().beam(ident,name,layer,a,b,width,height,moon_span,**meta)
  if not moon_span:return raw
  entry=self.members.pop();self.construction.addObject(raw);current=raw
  for sy in [-1,1]:
   tool=self.raw_box(ident+f'_SeatTool{sy}','BeamWidth+2','2*MaterialWidth','SeatZ+10000',f'({a[0]})-BeamWidth/2-1',f'{sy}*HallDepth/2-MaterialWidth','-10000')
   cut=self.doc.addObject('Part::Cut',ident+f'_Heel{sy}');cut.Base=current;cut.Tool=tool;cut.Refine=True;self.construction.addObject(cut);current=cut
  self.member(current,ident,name,layer,notes=entry['notes']+'端部底面以原生切削表达水平平座，承座范围2倍材厚为D级加工候选，不是实测梁端或历史榫卯。')
  self.members[-1]['endSeatInterpretation']=dict(grade='D',source='PROJECT',datum='SeatZ',toolWidth='2*MaterialWidth',method='native subtractive end heel; not added support mass',historical_joinery_verified=False)
  return current
 def frames(self):
  for i in [1,2]:
   x=self.x(i)
   self.beam(f'MAIN_X{i}','六椽明栿 · 月梁研究轮廓' if self.zg else '四椽主梁 · 节点待核包络',2,[x,'-HallDepth/2','MainZ'],[x,'HallDepth/2','MainZ'],moon_span='HallDepth',notes='主梁完整包络；月梁轮廓D。'+('ZG-PURLIN图16仅局部，整根形态待全图。' if self.zg else '不依据二手转述切分对接榫；DL-JOINT原文尚未取得。'))
   if self.zg:
    self.beam(f'GRASS_SIX_X{i}','六椽草栿 · 上层研究候选',3,[x,'-HallDepth/2','MainZ+0.825*BeamHeight'],[x,'HallDepth/2','MainZ+0.825*BeamHeight'],'BeamWidth','0.65*BeamHeight')
    z='LowerZ-PurlinRadius-0.325*BeamHeight'
    self.beam(f'FOUR_X{i}','四椽栿',3,[x,'-LowerY',z],[x,'LowerY',z],'BeamWidth','0.65*BeamHeight')
    for s in [-1,1]:self.post(f'FOUR_POST_X{i}_{s}',x,f'{s}*LowerY','MainZ+1.15*BeamHeight','LowerZ-PurlinRadius-0.65*BeamHeight')
   base='LowerZ-PurlinRadius' if self.zg else 'MainZ+BeamHeight/2'
   ping='UpperZ-PurlinRadius-BeamHeight/2'
   self.beam(f'PING_X{i}','平梁',3,[x,'-UpperY',ping],[x,'UpperY',ping])
   for s in [-1,1]:self.post(f'PING_POST_X{i}_{s}',x,f'{s}*UpperY',base,'UpperZ-PurlinRadius-BeamHeight')
   self.ridge_frame(f'X{i}',x)
  for sx,i in [(-1,1),(1,2)]:
   # End frames rest on longitudinal breast/ding members; no extra ground columns.
   for j,y in enumerate(['-UpperY','0','UpperY']):
    self.beam(f'DING_{sx}_{j}','丁栿/山面联络梁 · 支承候选',3,[self.x(i),y,'MainZ'],[f'{sx}*HallWidth/2',y,'MainZ'],'BeamWidth','BeamHeight')
   xr=f'{sx}*RidgeHalf';ping='UpperZ-PurlinRadius-BeamHeight/2'
   self.beam(f'END_PING_{sx}','山面太平梁/平梁 · 出际候选',3,[xr,'-UpperY',ping],[xr,'UpperY',ping])
   for sy in [-1,1]:self.post(f'END_POST_{sx}_{sy}',xr,f'{sy}*UpperY','MainZ+BeamHeight/2','UpperZ-PurlinRadius-BeamHeight')
   self.ridge_frame(f'END_{sx}',xr)
   for sy in [-1,1]:
    self.beam(f'CORNER_TIE_{sx}_{sy}','递角栿 · 屋角支承候选',3,[self.x(i),f'{sy}*HallDepth/2','MainZ'],[f'{sx}*HallWidth/2',f'{sy}*UpperY','MainZ'],'BeamWidth','0.6*BeamHeight')
 def post(self,ident,x,y,z0,z1):
  if self.eval(f'({z1})-({z0})')<=5:raise ValueError(('nonpositive support',ident,z0,z1))
  self.box(ident,'敦㮇/短柱 · 推断支承',3,'BeamWidth','BeamWidth',f'({z1})-({z0})',f'({x})-BeamWidth/2',f'({y})-BeamWidth/2',z0)
 def ridge_frame(self,ident,x):
  self.post('RIDGE_POST_'+ident,x,'0','UpperZ-PurlinRadius','RidgeZ-PurlinRadius')
  for sy in [-1,1]:self.beam(f'FORK_{ident}_{sy}','叉手 · 接头待核',3,[x,f'{sy}*UpperY','UpperZ-PurlinRadius'],[x,'0','RidgeZ-PurlinRadius'],'MaterialWidth','0.6*Module')
 def z(self,y,fold=False):
  # Piecewise slopes share exact purlin datums, including the explicit D fold.
  upper=f'RidgeZ+(UpperZ-RidgeZ)*min(({y});UpperY)/UpperY'
  if self.zg:return upper+f'+(LowerZ-UpperZ)*min(max(({y})-UpperY;0);LowerY-UpperY)/(LowerY-UpperY)+(EaveZ-LowerZ)*max(({y})-LowerY;0)/(RoofHalfY-LowerY)'
  return upper+f'+(EaveZ-UpperZ)*max(({y})-UpperY;0)/(RoofHalfY-UpperY)'
 def extent(self,y):
  return f'RidgeHalf+(RoofHalfX-RidgeHalf)*max(0;(({y})-LowerY)/(RoofHalfY-LowerY))' if self.zg else f'RidgeHalf+({y})'
 def rafter(self,ident,name,layer,a,b,radius,**meta):
  # Research stock laps across nominal support axes. End machining is separate.
  delta=[f'(({v})-({u}))' for u,v in zip(a,b)];length='sqrt('+ '+'.join(f'({d})^2' for d in delta)+')'
  aa=[f'({v})-2*RafterRadius*({d})/({length})' for v,d in zip(a,delta)]
  bb=[f'({v})+2*RafterRadius*({d})/({length})' for v,d in zip(b,delta)]
  self.round(ident,name,layer,aa,bb,radius,**meta)
  self.members[-1]['nominalSupportAxes']=[a,b];self.members[-1]['stockEndLap']=dict(formula='2*RafterRadius',grade='D',source='PROJECT',note='各段椽料跨过支点的研究备料余长；非实测椽长或已加工接头。净支点间距保持文献尺度，不能作为施工料长。')
 def roof(self):
  rows=['0','UpperY','LowerY','RoofHalfY'] if self.zg else ['0','UpperY','RoofHalfY']
  # ZG upper/lower rows are distinct; DL has four rafters plus eave reach.
  for k,y in enumerate(rows):
   x=self.extent(y);z=self.z(y,k==1)
   for sy in ([1] if k==0 else [-1,1]):
    self.round(f'PURLIN_{k}_{sy}','圆槫/檩 · 图线布置',4,[f'-({x})',f'{sy}*({y})',z],[x,f'{sy}*({y})',z],'PurlinRadius',geometry='C')
  for sx in [-1,1]:
   for k,y in enumerate(rows[1:],1):
    # Gable: only the lower hip has end purlins; hipped DL has both.
    if self.zg and k<2:continue
    x=self.extent(y);z=self.z(y,k==1)
    self.round(f'END_PURLIN_{sx}_{k}','山面槫 · 推断',4,[f'{sx}*({x})',f'-({y})',z],[f'{sx}*({x})',y,z],'PurlinRadius')
   for sy in [-1,1]:
    start='LowerY' if self.zg else 'UpperY'
    self.beam(f'HIP_{sx}_{sy}','大角梁 · 下檐角候选',4,[f'{sx}*({self.extent(start)})',f'{sy}*({start})',f'({self.z(start)})+PurlinRadius-150'],[f'{sx}*RoofHalfX',f'{sy}*RoofHalfY','EaveZ+PurlinRadius-150'],'350','400',notes='檐角承椽候选；截面及落点D，未查逐件角梁图，不作历史角梁认证。')
    if not self.zg:
     self.beam(f'UPPER_HIP_{sx}_{sy}','上段屋脊承椽材 · D级研究候选',4,[f'{sx}*RidgeHalf','0','RidgeZ+PurlinRadius-150'],[f'{sx}*(RidgeHalf+UpperY)',f'{sy}*UpperY','UpperZ+PurlinRadius-150'],'250','400',notes='为当前截椽布局明确建立的上段承椽候选，原图未取得，不能据几何补足断言实物存在此独立构件。')
    self.beam(f'CHILD_HIP_{sx}_{sy}','仔角梁 · 起翘暂拟',4,[f'{sx}*(RoofHalfX-1200)',f'{sy}*(RoofHalfY-1200)','EaveZ+300'],[f'{sx}*(RoofHalfX+200)',f'{sy}*(RoofHalfY+200)','EaveZ+120'],'200','220')
  n=math.ceil(2*self.p.RoofHalfX/self.p.RafterSpacing)
  for index in range(n):
   x=f'(-1+2*({index}+0.5)/{n})*RoofHalfX';xx=abs((-1+2*(index+.5)/n)*self.p.RoofHalfX)
   cut=max(0,(xx-self.p.RidgeHalf)*(self.p.RoofHalfY-self.p.LowerY)/(self.p.RoofHalfX-self.p.RidgeHalf)+self.p.LowerY) if self.zg and xx>self.p.RidgeHalf else max(0,xx-self.p.RidgeHalf) if not self.zg else 0
   boundary=f'max(0;LowerY+(abs({x})-RidgeHalf)*(RoofHalfY-LowerY)/(RoofHalfX-RidgeHalf))' if self.zg and xx>self.p.RidgeHalf else f'max(0;abs({x})-RidgeHalf)' if not self.zg else '0'
   for k,(a,b) in enumerate(zip(rows,rows[1:])):
    if cut>=self.eval(b)-1:continue
    start=f'max({a};{boundary})'
    for sy in [-1,1]:self.rafter(f'RAF_FB_{index}_{k}_{sy}','前后坡圆椽 · 间距/端接推断',5,[x,f'{sy}*({start})',f'({self.z(start,k==1)})+PurlinRadius+RafterRadius'],[x,f'{sy}*({b})',f'({self.z(b,k+1==1)})+PurlinRadius+RafterRadius'],'RafterRadius')
  for index in range(-12,13):
   y=f'{index}/13*'+('LowerY' if self.zg else 'RoofHalfY');ya=f'abs({y})'
   for sx in [-1,1]:
    x0='RidgeHalf' if self.zg else self.extent(ya);z0=self.z('LowerY') if self.zg else self.z(ya)
    if not self.zg and abs(index/13*self.p.RoofHalfY)<self.p.UpperY:
     self.rafter(f'RAF_END_UP_{sx}_{index+12}','山面上段椽 · 折线/端接D',5,[f'{sx}*({x0})',y,f'({z0})+PurlinRadius+RafterRadius'],[f'{sx}*(RidgeHalf+UpperY)',y,'UpperZ+PurlinRadius+RafterRadius'],'RafterRadius')
     x0='RidgeHalf+UpperY';z0='UpperZ'
    self.rafter(f'RAF_END_{sx}_{index+12}','山面椽 · 椽列推断',5,[f'{sx}*({x0})',y,f'({z0})+PurlinRadius+RafterRadius'],[f'{sx}*RoofHalfX',y,'EaveZ+PurlinRadius+RafterRadius'],'RafterRadius')
  for sy in [-1,1]:
   for k,(a,b) in enumerate(zip(rows,rows[1:])):
    self.roof_panel(f'ROOF_FB_{sy}_{k}',[(f'-({self.extent(a)})',f'{sy}*({a})',self.z(a,k==1)),(self.extent(a),f'{sy}*({a})',self.z(a,k==1)),(self.extent(b),f'{sy}*({b})',self.z(b,k+1==1)),(f'-({self.extent(b)})',f'{sy}*({b})',self.z(b,k+1==1))])
  for sx in [-1,1]:
   points=[(f'{sx}*RidgeHalf','-LowerY',self.z('LowerY')),(f'{sx}*RidgeHalf','LowerY',self.z('LowerY')),(f'{sx}*RoofHalfX','RoofHalfY','EaveZ'),(f'{sx}*RoofHalfX','-RoofHalfY','EaveZ')] if self.zg else [(f'{sx}*RidgeHalf','0','RidgeZ'),(f'{sx}*RoofHalfX','-RoofHalfY','EaveZ'),(f'{sx}*RoofHalfX','RoofHalfY','EaveZ')]
   if self.zg:self.roof_panel(f'ROOF_END_{sx}',points)
   else:
    self.roof_panel(f'ROOF_END_UP_{sx}',[(f'{sx}*RidgeHalf','0','RidgeZ'),(f'{sx}*(RidgeHalf+UpperY)','-UpperY','UpperZ'),(f'{sx}*(RidgeHalf+UpperY)','UpperY','UpperZ')])
    self.roof_panel(f'ROOF_END_{sx}',[(f'{sx}*(RidgeHalf+UpperY)','-UpperY','UpperZ'),(f'{sx}*(RidgeHalf+UpperY)','UpperY','UpperZ'),(f'{sx}*RoofHalfX','RoofHalfY','EaveZ'),(f'{sx}*RoofHalfX','-RoofHalfY','EaveZ')])
 def roof_panel(self,ident,points):
  super().roof_panel(ident,points)
  m=self.members[-1];m['gaps']=[self.case+'-G04'];self.doc.getObject(m['object']).GapIds=','.join(m['gaps'])
 def enclosure(self):
  self.box('BASE','台基 · 示意',7,'HallWidth+1000','HallDepth+1000','450','-HallWidth/2-500','-HallDepth/2-500','-450',sources=['PROJECT'],gaps=[self.case+'-G04'])
  for sx in [-1,1]:self.box(f'WALL_SIDE_{sx}','山墙 · 示意',7,'WallThickness','HallDepth','ColumnHeight',f'{sx}*HallWidth/2-WallThickness/2','-HallDepth/2','0',sources=['PROJECT'],gaps=[self.case+'-G04'])
  for sy in [-1,1]:
   for i in [0,2]:self.box(f'WALL_END_{sy}_{i}','檐墙 · 门窗位置示意',7,'EndBay','WallThickness','ColumnHeight',self.x(i),f'{sy}*HallDepth/2-WallThickness/2','0',sources=['PROJECT'],gaps=[self.case+'-G04'])
  door_y='-HallDepth/2' if self.zg else '0'
  for sx in [-1,1]:self.box(f'DOOR_{sx}','板门 · 形制示意',6,'MidBay/2-100','80','ColumnHeight-300',f'{sx}*MidBay/2' if sx<0 else '0',door_y,'0',gaps=[self.case+'-G04'])
  for i in [0,2]:
   for k in range(9):self.box(f'WINDOW_{i}_{k}','直棂窗 · 位置/截面推断',6,'50','70','ColumnHeight-1800',f'({self.x(i)})+EndBay*({k}+1)/10','-HallDepth/2','1400',gaps=[self.case+'-G04'])
  for sx in [-1,1]:self.round(f'FINIAL_{sx}','脊端饰物 · 包络示意',7,[f'{sx}*RidgeHalf','0','RidgeZ'],[f'{sx}*RidgeHalf','0','RidgeZ+1000'],'250',top_radius='80',sources=['PROJECT'],gaps=[self.case+'-G04'])
 def build(self):
  self.columns();self.doc.recompute();
  from building_brackets import build_brackets
  build_brackets(self);self.doc.recompute();self.frames();self.doc.recompute();self.roof();self.enclosure();self.doc.recompute()
  for m in self.members:
   o=self.doc.getObject(m['object']);prop='LinkPlacement.Base.z' if o.TypeId=='App::Link' else 'Placement.Base.z'
   old={k.lstrip('.'):v for k,v in o.ExpressionEngine}.get(prop,'0')
   o.setExpression(prop,f'({old})+{m["layer"]}*Params.LayerSpacing*Params.Explode*Params.OutputScale')
  self.doc.recompute()
  for o in self.doc.Objects:
   if 'Visibility' in o.PropertiesList:o.Visibility=False
  self.root.Visibility=True
  for g in self.groups:g.Visibility=True
  for m in self.members:self.doc.getObject(m['object']).Visibility=True
  folder=ROOT/'assemblies/buildings'/self.version['id'];folder.mkdir(parents=True,exist_ok=True)
  self.doc.saveAs(str(folder/(self.version['id']+'.FCStd')))
  dump(folder/'members.json',dict(building=self.config['id'],variant=self.version['id'],revision=self.version['revision'],layers=LAYERS,members=self.members,bracket_recipe=self.bracket_recipe,brackets=self.bracket_checks,bracket_members=self.bracket_parts,seat_candidates=self.bracket_seats,continuous_fang_runs=self.fang_runs,historical_inventory_verified=False,historical_joinery_verified=False,printed=False))
  (folder/'README.md').write_text(f'# {self.doc.Label}\n\n专用参数化整殿研究草模；{len(self.members)}个建模实例，不是实物历史件数。自包含原生FreeCAD装配，内部链接无外部源依赖。\n\nParams尺寸为实物mm，OutputScale默认1:50，原生Explode支持分层。主体木构参数驱动；示意屋面轮廓、椽列数量随脚本重建。形制、尺寸、位置、连接分别标注，见members.json与data/buildings/{self.case}.json。未核的接头保留交叠，不是加工生产件。\n\n全部原始来源/缺口见docs/buildings/{self.case}.md；STEP/STL从对应保存源文件导出。未做历史榫卯认证、承载分析或实物打印。\n')
  print('SAVED',self.version['id'],len(self.members),flush=True);App.closeDocument(self.doc.Name)

def build(case):
 cfg=json.loads((ROOT/'data/buildings'/(case+'.json')).read_text())
 for v in cfg['variants']:Study(cfg,v).build()
