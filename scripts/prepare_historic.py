"""Evidence-tagged millimetre configurations for four historical research cases.

This is a reproducible research interpretation, not a measured-detail dataset.
No geometric model is created here: all geometry is made by build_historic.py.
"""
import argparse,json,shutil,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def ev(value,grade,source,note,unit='mm'):
 return dict(value=value,grade=grade,source=source,note=note,unit=unit)
CASES=[
 dict(key='ZG',id='ASM-006',building='镇国寺万佛殿',title='七铺作双抄双下昂',h=214,q=107,w=153,jumps=[417.3,722.25,1123.5,1444.5],inner=722.25,root=[465.45,449.4,321,304.95,288.9,115.56],small=[256.8,240.75,176.55,160.5,160.5,64.2],mud=1011.15,slow=1621.05,ling=898.8,slope=.40,tail=1605,source='SRC-012',pages='PDF7–9 / 59–61页，表2–4及表达式4',
  evidence={'MaterialHeight':ev(214,'B','SRC-012 §2.1','测绘报告研究推定值，非本项目现场测量'), 'MaterialWidth':ev(153,'B','SRC-012 §2.1','研究推定材厚；测量汇总另有155.7mm，不混为同一数值'), 'ModuleHeight':ev(321,'B','SRC-012 §2.1','作者采用的足材模数'), 'OuterReach':ev(1444.5,'B','SRC-012 §4.2','4.5×321；实测转引总出跳1452mm另存'), 'MeasuredOuterReach':ev(1452,'A','SRC-012 §4.2','732.4+719.5；论文转引测绘报告均值'), 'MeasuredRootWidth':ev(475.1,'A','SRC-012 表2','文献实测均值；模型采用作者厘定465.45，不能称475.1'), 'MudLength':ev(1011.15,'B','SRC-012 表3','3.15M；实测转引1007mm'), 'SlowLength':ev(1621.05,'B','SRC-012 表3','5.05M；实测转引1641mm'), 'AngSlope':ev(.4,'D','本轮假设','未取得该昂逐件图；不得作现场斜率',unit='比'), 'AngTail':ev(1605,'D','本轮假设','暂取5M后尾水平投影，不是实测昂长')}),
 dict(key='DL',id='ASM-007',building='独乐寺山门',title='五铺作双抄',h=240,q=120,w=170,jumps=[435,870],inner=870,root=[520,500,365,350,310,120],small=[280,260,195,180,180,60],mud=1040,slow=1740,ling=1040,slope=0,tail=0,source='SRC-013',pages='PDF7 / 30页表四；PDF12–13 / 35–36页山门分析、图八九',
  evidence={'MaterialHeight':ev(240,'A','SRC-013 表四','文献汇总的山门单材高'), 'ModuleHeight':ev(360,'A','SRC-013 表四','单材240+栔120'), 'MaterialWidth':ev(170,'D','本轮假设','表四未给该值；等待山门逐件图'), 'OuterReach':ev(870,'A','SRC-013 表四','总出跳；435+435分配为本轮假设'), 'Jump1':ev(435,'D','本轮假设','以总出跳等分，未取得单跳实测'), 'MudLength':ev(1040,'D','本轮假设','按435跳心及端部85估置，非实测栱长'), 'SlowLength':ev(1740,'D','本轮假设','扶壁展示长度，不能作实物尺寸'), 'RootWidth':ev(520,'D','本轮假设','栌斗包络待详图'), 'PuzuoHeight':ev(1650,'A','SRC-013 表四','原文铺作层高控制尺寸；本轮未含檩，不能直接对比模型总高')}),
 dict(key='BG',id='ASM-008',building='保国寺大殿',title='七铺作双抄双下昂',h=215,q=87,w=145,jumps=[500,1000,1500,2000],inner=1000,root=[570,570,400,400,310,120],small=[270,250,190,175,155,68],mud=1130,slow=1800,ling=1130,slope=.36,tail=5300,source='SRC-015',pages='图2当心间西视现状横剖面；图5–9柱斗分瓣；图12复原横剖面',
  evidence={'MaterialHeight':ev(215,'D','本轮假设','用材暂拟；未取得2012专著测绘表，待统一核实'), 'MaterialWidth':ev(145,'D','本轮假设','用材暂拟，不以网络概述冒充原始测绘'), 'QiHeight':ev(87,'D','本轮假设','暂拟栔高，待原测表'), 'OuterReach':ev(2000,'C','SRC-015 图2','原图3m比例尺约108px；檐柱x247至外端约175，约2m；低分辨率估读，非明数'), 'AngTail':ev(5300,'C','SRC-015 图2','前檐柱x247至前内柱约438，按36px/m约5.3m；轴线识别、变形和图像分辨率影响大'), 'AngSlope':ev(.36,'C','SRC-015 图2','前檐长昂斜线低分辨率估读；不宣称古法固定斜率',unit='比'), 'RootWidth':ev(570,'D','本轮假设','瓜瓣栌斗包络；8瓣为展示解释，不推定每一檐柱瓣数一致'), 'MudLength':ev(1130,'D','本轮假设','待测绘详图'), 'SlowLength':ev(1800,'D','本轮假设','待测绘详图')}),
 dict(key='FG',id='ASM-009',building='佛光寺东大殿',title='七铺作双抄双下昂',h=315,q=126,w=210,jumps=[546,987,1533,1974],inner=987,root=[672,672,462,462,420,168],small=[336,336,252,252,252,126],mud=1302,slow=2184,ling=1218,slope=21/47,tail=2205,source='SRC-014',pages='讲稿PDF17、26–28；SRC-012 PDF14附表1',
  evidence={'MaterialHeight':ev(315,'B','SRC-014 PDF27','讲稿15分×21；未冒充每件现状实测'), 'MaterialWidth':ev(210,'B','SRC-014 PDF26','手工样本统计后采用210；去特异均值210.3'), 'ModuleHeight':ev(441,'B','SRC-014 PDF27','讲稿采用21分；实测均值431.3等另列，不混用'), 'OuterReach':ev(1974,'B','SRC-014 PDF28、33','94分×21；实测一二跳992.4、三四跳980.4另存'), 'Jump1':ev(546,'B','SRC-014 PDF27','由25.9分测量近似为26分；不是原文明确厘定的单跳'), 'MudLength':ev(1302,'B','SRC-012 附表1；SRC-014 PDF27','取62×21；附表抽样1300、参考1290并存'), 'SlowLength':ev(2184,'B','SRC-012 附表1','取104×21；附表抽样2175、参考2190，非唯一设计结论'), 'AngSlope':ev(21/47,'B','SRC-014 PDF28','研究者采用的昂制斜率',unit='比'), 'AngTail':ev(2205,'D','本轮假设','105分展示尾段；未取得原件全长')}),
]
COMMON=['依据公开研究资料建立的类型研究复原；具体轴位尚未落实，不能称该建筑某轴位实物的逐件精确复制。','尺寸证据A实测转引、B文献复原、C图线推导、D本轮假设；源件参数卡逐项保留。','卷杀折线、欹凹、端部坐斗和隐蔽交口为研究简化；原生布尔适配不代表传统榫卯定稿。','未包括完整屋架、连续枋交口、柱身及制造公差；未经打印、木工锁定或承载验证。']
def generate():
 registry=[];outputs={}
 for c in CASES:prepare(c,registry,outputs)
 outputs['data/historic-components.json']=registry
 outputs['data/cases/index.json']=[dict(id=c['id'],key=c['key'],building=c['building'],status='首轮研究复原 / 待集中核实',source=c['source'],evidence=c['evidence']) for c in CASES]
 return outputs

def main(output_root=None):
 if output_root is None:raise ValueError('Legacy initializer is not a daily rebuild command; specify --output-root NEW_DIRECTORY')
 if Path(output_root).is_symlink():raise ValueError('Initialization destination must not be a symlink')
 target=Path(output_root).resolve()
 if target==ROOT or ROOT.is_relative_to(target) or (target.is_relative_to(ROOT) and not target.is_relative_to(ROOT/'tmp')):raise ValueError('Initialization may not target maintained project directories; use a new isolated directory')
 if target.exists():raise ValueError('Initialization destination must not exist; existing data will never be overwritten')
 outputs=generate();target.parent.mkdir(parents=True,exist_ok=True)
 staging=Path(tempfile.mkdtemp(prefix='.historic-init-',dir=target.parent))
 try:
  for relative,data in outputs.items():
   path=staging/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
  (staging/'README.md').write_text('# 历史初始化草案\n\n此目录为最初四案例数据的隔离重现，不含后续共享形制迁移、角色分类及候选整改。不是当前项目权威数据，不能复制回项目覆盖 data。日常重建读取项目当前 JSON，见 docs/rebuild-workflow.md。\n')
  # Exclusive destination reservation also refuses a directory created after preflight.
  target.mkdir()
  # Partial new output is kept for diagnosis if an OS-level move fails.
  for child in staging.iterdir():child.rename(target/child.name)
 finally:shutil.rmtree(staging)
 print('Initialized isolated legacy draft:',target)

def prepare(c,registry,outputs):
 k=c['key'];h,q,w=c['h'],c['q'],c['w'];m=h+q;root=c['root'];sd=c['small'];j=c['jumps'];reach=j[-1];seat=root[4]-root[5]
 refs=[dict(title=s['title'],url=s['url']) for s in json.loads((ROOT/'data/cases/sources.json').read_text()) if s['id'] in {c['source'],'SRC-012' if k=='FG' else 'SRC-016' if k=='BG' else c['source']}]
 def part(suffix,name,geometry,vals,grade='D',note='本轮展示假设，详见案例尺寸表'):
  ident=f'{k}-{suffix}';params={}
  for key,v in vals.items():
   proof=c['evidence'].get({'Height':'MaterialHeight','Thickness':'MaterialWidth','Length':'MudLength' if suffix=='MUD' else 'SlowLength' if suffix=='SLOW' else '', 'Slope':'AngSlope','Rear':'AngTail'}.get(key,''))
   if key=='Height' and geometry=='gong' and abs(v-(h+q))<1e-6:proof=c['evidence'].get('ModuleHeight')
   if geometry in ['dou','lobed','box']:proof=None
   parameter_grade='D' if key in ['Roll','Drop','Slot'] else grade
   params[key]=dict(value=v,label={'Length':'长度','Thickness':'厚度','Height':'高度','Rear':'后尾投影','Front':'前出投影','Slope':'斜率','OutputScale':'输出缩尺'}.get(key,key),unit='倍' if key=='OutputScale' else '比' if key=='Slope' else 'mm',description=f"{proof['grade']} · {proof['source']} · {proof['note']}" if proof else f'{parameter_grade} · {note}')
  params['OutputScale']=dict(value=.05,label='输出缩尺',unit='倍',description='独立输出缩尺1:20；另验证1:10，不改变历史尺寸')
  spec=dict(id=ident,name=c['building']+'·'+name,kind='dou' if geometry in ['dou','lobed'] else 'ang' if geometry=='ang' else 'gong' if geometry=='gong' else 'accessory',geometry=geometry,asset_class='专用模型',status='实物案例研究件 / 待核实',tradition=c['building']+' / 实物研究',parameters=params,evidence=c['source'],source_pages=c['pages'],source_references=refs,geometry_scope='该案例专用未加工模板；内部接头含暂拟',scale_note='历史尺寸单位毫米；默认1:20，另验1:10。',assumptions=COMMON+[note])
  registry.append(spec);return ident
 parts={}
 for suffix,dims,g in [('ROOT',root,'lobed' if k=='BG' else 'dou'),('SMALL',sd,'dou')]:
  L,W,BL,BW,H,E=dims
  vals=dict(Length=L,Width=W,BottomLength=BL,BottomWidth=BW,Height=H,Ear=E,Shoulder=H*.4,Slot=w)
  parts[suffix]=part(suffix,'瓜瓣栌斗' if k=='BG' and suffix=='ROOT' else '柱头栌斗' if suffix=='ROOT' else '长开小斗',g,vals,'B' if k=='ZG' else 'D',c['pages']+'；斗耳槽深、凹曲面和方向为展示解释；斗为双向槽，原开口方向仍待逐件核实')
 for suf,L,H,n in [('HUA1',2*j[0]+sd[2],m,'第一跳华栱'),('HUA2',2*j[1]+sd[2],m,'第二跳华栱'),('MUD',c['mud'],h,'泥道栱'),('SLOW',c['slow'],h,'正心慢栱展示段'),('LING',c['ling'],h,'令栱'),('HUAHEAD',reach+sd[2]/2+c['inner'],h,'承昂华头子前段研究件')]:
  if suf=='HUAHEAD' and len(j)==2:continue
  vals=dict(Length=L,Thickness=w,Height=H,TipHeight=h,Roll=min(j[0]*.35,L*.13),Drop=h*.35)
  if suf=='HUAHEAD':
   vals['Rear']=-(j[1]-sd[2]/2);vals['Front']=(j[2] if len(j)>2 else j[1])+sd[2]/2;vals['Length']=vals['Rear']+vals['Front']
  if suf=='HUA2' and k=='ZG':L=1605;vals['Length']=L # author reconstructed 5M, not measured 1630.
  parts[suf]=part(suf,n,'gong',vals,'B' if k=='ZG' and suf in ['MUD','SLOW','HUA2'] else 'D',('镇国寺正心慢栱实际与柱头枋隐刻关系未完整复原，本件仅展示横向占位。' if suf=='SLOW' and k=='ZG' else '两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。'))
 for suf,L,H,n in [('FANG',c['slow'],q,'柱头枋截段'),('TI',c['ling']*.8,q,'替木'),('SHUA',reach+c['inner']+w,h,'耍头—里转横材'),('SUPPORT',w,q,'昂尾承压展示块')]:
  parts[suf]=part(suf,n,'box',dict(Length=L,Thickness=w,Height=H),'D','连接与端部轮廓待详图；直方仅表示本轮支承包络，不冒充已复原的耍头雕形。')
 if len(j)>2:
  for n in [1,2]:
   gap=j[n+1]-j[n];front=j[n+1]
   vals=dict(Rear=c['tail'],Front=front+sd[2]/2,Seat=j[n],Thickness=w,Height=h,Tip=h*.18,Slope=c['slope'])
   parts['ANG'+str(n)]=part('ANG'+str(n),f'第{n}下昂完整研究身','ang',vals,'D','后尾按已取得图版的支承关系研究；前端水平承座及昂鼻轮廓为暂拟，不声称原件全长与交口已核。')
 items=[]
 def add(i,p,x=0,y=0,z=0,rot=0,layer=0,priority=20,role='',context=False):
  items.append(dict(id=i,part=parts[p],name=role or i,x=str(round(x,6)),y=str(round(y,6)),z=str(round(z,6)),rotation_z=rot,layer=layer,priority=priority,role=role or i,context=context,machined=True,evidence_grade='D',placement_basis='层位与连接为本轮研究布置；详见尺寸和缺口表'))
 add('LuDou','ROOT',role='柱头栌斗',priority=5)
 add('Hua1','HUA1',z=seat,layer=1,priority=30,role='第一跳华栱')
 add('Mud','MUD',z=seat+q,rot=90,layer=1,priority=20,role='泥道栱')
 # Small blocks seat on the low ends of the foot-height hua arms.
 for sign in [-1,1]:add('D1'+('O' if sign>0 else 'I'),'SMALL',x=sign*j[0],z=seat+h,rot=0,layer=2,priority=40,role='一跳小斗')
 add('Hua2','HUA2',z=seat+m,layer=3,priority=60,role='第二跳华栱')
 # Root longitudinal tie, with two end blocks; beams are cut by crossing members.
 add('Slow','SLOW',z=seat+m+q,rot=90,layer=3,priority=50,role='正心慢栱展示段')
 for sign in [-1,1]:
  add('DMud'+str(sign).replace('-','N'),'SMALL',y=sign*(c['mud']-sd[2])/2,z=seat+m,rot=90,layer=2,priority=45,role='泥道栱上散斗')
  add('DSlow'+str(sign).replace('-','N'),'SMALL',y=sign*(c['slow']-sd[2])/2,z=seat+2*m,rot=90,layer=4,priority=65,role='慢栱上散斗')
 add('RootFang','FANG',z=seat+2*m+q,rot=90,layer=5,priority=70,role='柱头枋截段')
 for sign in [-1,1]:
  add('D2'+('O' if sign>0 else 'I'),'SMALL',x=sign*j[1],z=seat+m+h,layer=4,priority=65,role='二跳小斗')
 # Outer and inner two-jump cross arms, first jump is intentionally stealing-heart.
 for sign in [-1,1]:
  add('Cross2'+('O' if sign>0 else 'I'),'LING',x=sign*j[1],z=seat+2*m,rot=90,layer=5,priority=75,role='二跳横栱')
  for s in [-1,1]:add('DCross'+str(sign).replace('-','N')+str(s).replace('-','N'),'SMALL',x=sign*j[1],y=s*(c['ling']-sd[2])/2,z=seat+2*m+h,rot=90,layer=6,priority=80,role='横栱端散斗')
 if len(j)==2:
  add('Shua','SHUA',x=(reach-c['inner'])/2,z=seat+2*m+q,layer=5,priority=85,role='耍头—里转横材包络')
  topfloor=seat+2*m;outer=reach
 else:
  add('HuaHead','HUAHEAD',z=seat+2*m-h/2,layer=3,priority=68,role='承昂华头子前段')
  for n in [1,2]:
   z=seat+(n+1)*m+q/2
   add('Ang'+str(n),'ANG'+str(n),z=z,layer=5+2*(n-1),priority=90+n*10,role=f'第{n}下昂')
   add('DAng'+str(n),'SMALL',x=j[n+1],z=z+h,layer=6+2*(n-1),priority=95+n*10,role='昂头小斗')
  topfloor=seat+4*m+q/2;outer=reach
  add('OuterLing','LING',x=outer,z=topfloor,rot=90,layer=9,priority=130,role='外跳令栱')
  for s in [-1,1]:add('DOuter'+str(s).replace('-','N'),'SMALL',x=outer,y=s*(c['ling']-sd[2])/2,z=topfloor+h,rot=90,layer=10,priority=140,role='令栱端散斗')
  # Explicit partial roof reaction context for long tails, dimensions are D.
  for n in [1,2]:
   x=-c['tail']+w/2;z=seat+(n+1)*m+q/2+c['slope']*(j[n]-x)+h
   add('TailSeat'+str(n),'SUPPORT',x=x,z=z,layer=10+n,priority=160+n,role='昂尾承压关系展示块',context=True)
  add('Shua','SHUA',x=(reach-c['inner'])/2,z=seat+3*m+q,layer=7,priority=125,role='耍头—里转横材包络')
 # Ties atop end blocks, with explicit overlap providing a conservative bearing model.
 for sign in [-1,1]:
  x=outer if sign>0 else -j[1];z=(topfloor if sign>0 else seat+2*m)+h+sd[4]-sd[5]
  add('Bearing'+('O' if sign>0 else 'I'),'TI',x=x,z=z,rot=90,layer=12,priority=180,role='替木支承展示段',context=True)
 cfg=dict(id=c['id'],name=c['building']+'·'+c['title']+'（研究复原）',version='0.1.0',display_status='实物案例研究复原 / 待核实',mm_per_fen=.05,output_scale=.05,coordinate_unit='mm',exploded_step_fen=350,layers=['柱头栌斗','底层华栱与泥道栱','一跳小斗','第二跳与扶壁慢栱','二跳小斗','横栱与第一下昂','横栱小斗','第二下昂与耍头','昂头小斗','外跳令栱','令栱小斗与昂尾支承','后尾支承','替木展示'],special_components={},source_inventory={},inventory_basis='本轮建模BOM，不是已核历史构件清单',source_references=refs,evidence=c['source'],source_pages=c['pages'],research_doc='cases/'+k+'.md',assumptions=COMMON+['本轮没有逐朵测绘轴号，不捏造实物轴位；采用出版图示正身类型。','耍头使用直方包络、正心慢栱隐刻关系及内侧上部铺作未完整定稿；详见逐案待核项。'],instances=items)
 outputs['data/assemblies/'+c['id']+'.json']=cfg
 outputs['data/cases/'+k+'.json']=dict(**c,parts=parts,modeling_grade='research',axis='出版图示代表类型；具体轴位待核',evidence_levels={'A':'实测转引','B':'文献复原','C':'图线推导','D':'展示假设'})
if __name__=='__main__':
 parser=argparse.ArgumentParser(description='Legacy draft initializer; never a maintained-project rebuild');parser.add_argument('--output-root',type=Path);args=parser.parse_args()
 try:main(args.output_root)
 except ValueError as error:parser.error(str(error))
