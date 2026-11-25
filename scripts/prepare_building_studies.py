"""Evidence registries for ZG/DL; raw research files remain ignored in tmp/."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def source(i,title,url,locator,status,file=None):
 d=dict(id=i,title=title,url=url,locator=locator,status=status,role='尺寸或构造关系依据；采用范围逐参数另列')
 if file and (ROOT/'tmp/pdfs'/file).exists():d['sha256']=hashlib.sha256((ROOT/'tmp/pdfs'/file).read_bytes()).hexdigest()
 return d
ZG_PAPER='https://www.jgcm.ac.cn/jah/cn/article/pdf/preview/10.12329/20969368.2024.02006.pdf'
DL_PAPER='https://img.dpm.org.cn/Uploads/File/2023/12/19/u658143342065c.pdf'
KOREAN='https://portal.nrich.go.kr/file_link/Report/2014_%EB%AC%B8%ED%99%94%EC%9E%AC%EC%A0%9C47%EA%B6%8C%EC%A0%9C4%ED%98%B8_%ED%95%9C%EC%A4%91%EB%AA%A9%EC%A1%B0%EA%B1%B4%EC%B6%95%EB%8F%84%EB%A6%AC%EA%B2%B0%ED%95%A9%EB%B0%A9%EC%8B%9D%EB%B3%80%EC%B2%9C%EC%97%90%EA%B4%80%ED%95%9C%EB%B9%84%EA%B5%90%EC%97%B0%EA%B5%AC_02_%ED%95%99%EC%88%A0%EC%A7%80.pdf'
SOURCES={
'ZG':[
 source('ZG-2024','肖旻《镇国寺大殿尺度规律研究》，2024，53–68',ZG_PAPER,'印刷54–55页§2与表1；59–61页表2–4','全文已查；实测转引、2013报告推定与作者2024假说分开','zhenguo.pdf'),
 source('ZG-2013','刘畅等《山西平遥镇国寺万佛殿与天王殿精细测绘报告》，2013','https://www.megbook.com.tw/mall/detail.jsp?proID=2097735','木作、屋架、理想模型与形变章节目录','目录/书目已核；本轮未取得整书，不能冒称已查原图'),
 source('ZG-PURLIN','Cha Ju-hwan，韩中木构檩梁结合方式比较，2014',KOREAN,'PDF18 / 印刷39页，图16及照片4，图注明确转引2013报告','完整公开论文已取得；局部梁架图线与实拍，仅用于关系核对','zg-purlin-2014.pdf'),
 source('ZG-PHOTO','Patrick20242023，殿内梁架特写，2024-04-08','https://commons.wikimedia.org/wiki/File:殿内梁架特写.jpg','原图；仅观察可见构件层次，不能据照片直接认定隐藏榫卯','原始实拍出处、作者及CC BY-SA 4.0已核；不在下载包分发照片'),
],
'DL':[
 source('DL-2023','王一臻、徐怡涛《辽代建筑营造“大尺”与尺度构成研究》，2023，24–47',DL_PAPER,'印刷29页表3、30页表4；34–36页§3.4、表8及图8–9','全文已查；转引1998成果与334mm/尺假说分开','dule.pdf'),
 source('DL-2007','杨新《蓟县独乐寺》，文物出版社，2007','https://icomoschina.org.cn/Upload/File/202108/20210804181048_6645.pdf','2023论文图8–9注明底图来自此书241、242页','书目及转引页已核；整书与原始全套详图未取得'),
 source('DL-DING','丁垚《蓟县独乐寺山门》','https://arch.tju.edu.cn/info/1293/3648.htm','作者官方书目列2017、2020；版次待原书版权页','专著书目已核；未取得正文'),
 source('DL-JOINT','孙立娜、丁垚，山门新发现榫卯痕迹调查（2013）；主梁节点新发现（2014）','https://camlab.fas.harvard.edu/event/the-discovery-of-dule-temple/','学术机构作者书目；2013原题另见北京建筑大学作者书目','仅核实研究线索，原文未取得；不采用二手节点结论'),
]}
LABELS={'documented':'文献有据','explicit_gap':'文献明确缺口','not_acquired':'本项目资料待取得/待核','inferred':'推断补足','schematic':'示意简化'}
def p(value,description,source,locator,grade='D',status='inferred',unit='mm'):
 return dict(value=value,description=description,source=source,locator=locator,grade=grade,status=status,unit=unit,applicability='仅验证本建筑默认研究规格及报告扰动点；非通用历史规格；输出缩尺独立')
def make(case):
 zg=case=='ZG';paper=case+'-2024' if zg else 'DL-2023'
 versions=[]
 for variant,ideal in [(case+'-RECORD',False),('ZG-ZUCAI' if zg else 'DL-DACHI',True)]:
  if zg:
   vals={'MidBay':4494 if ideal else 4481.3,'EndBay':3531 if ideal else 3505.7,'DepthMid':3691.5 if ideal else 3676.8,'DepthEnd':3531 if ideal else 3505.7,'ColumnHeight':3531 if ideal else 3420,'Module':321,'MaterialWidth':153,'MaterialHeight':214,'BracketHeight':1605 if ideal else 1621.8,'RoofRise':3531 if ideal else 3534.3,'Reach':1444.5 if ideal else 1452}
  else:
   vals={'MidBay':6012 if ideal else 6060,'EndBay':5010 if ideal else 5060,'DepthMid':4342 if ideal else 4280,'DepthEnd':4342 if ideal else 4280,'ColumnHeight':4342 if ideal else 4340,'Module':364.73 if ideal else 360,'MaterialWidth':173.68 if ideal else 170,'MaterialHeight':260.52 if ideal else 240,'BracketHeight':1670 if ideal else 1650,'RoofRise':2672 if ideal else 2580,'Reach':868.4 if ideal else 870,'PurlinOffset':2421.5 if ideal else 2415}
  names={'MidBay':'正面明间跨度','EndBay':'正面次间跨度','DepthMid':'进深中间跨度（DL为一间进深）','DepthEnd':'进深次间跨度（DL与一间进深一致）','ColumnHeight':('平柱高约数；原地面未明' if zg else '平柱高；论文转引记录'),'Module':'足材高研究模数','MaterialWidth':'材厚','MaterialHeight':'单材高','BracketHeight':('栌斗底至令栱所承替木顶；不含檩径' if zg else '栌斗底至橑檐槫上皮；含替木及檩径'),'RoofRise':'屋架举高；同直径檩上下皮差作一致换算','Reach':'柱心至橑檐槫水平出跳','PurlinOffset':'脊槫至平槫水平距离'}
  params={}
  for key,value in vals.items():
   loc='印刷54–55页§2及表1' if zg else '表3/4/8及图8–9'
   grade='B' if ideal else ('A' if (not zg or key in ['MidBay','EndBay','DepthMid','DepthEnd','ColumnHeight','Reach']) else 'B')
   status='documented'
   note='作者研究解释，非现状实测' if ideal else '论文转引记录；非本项目实测，非原书全图已取得'
   if zg and key in ['BracketHeight','RoofRise'] and not ideal:grade='C';note='由论文转引106分/231分×15.3换算；非实测高度'
   if not zg and key=='MaterialWidth':grade='D';status='inferred';note='沿用既有案例170厚作显示补足；表4未给材厚，不能从240/360推定'
   if not zg and ideal and key in ['Module','MaterialHeight','MaterialWidth']:
    note='表8足材364.73；材高15×17.368、厚10×17.368为本项目按比例构形，不等于每件实测'
    if key!='Module':grade='D';status='inferred'
   params[key]=p(value,names[key]+'；'+note,paper,loc,grade,status)
  assumptions={'Fen':(vals['Module']/21,'仅作为铺作几何构形辅助单位，不代表两案单材均15分'), 'ColumnRadius':(230 if zg else 255,'柱半径约数与统一重复；非逐柱实测'), 'BeamWidth':(330 if zg else 380,'统一梁厚补足'), 'BeamHeight':(650 if zg else 550,'主梁研究截面'), 'PurlinRadius':(130 if zg else 140,'檩半径统一补足'), 'RafterRadius':(55 if zg else 60,'椽半径补足'), 'RafterSpacing':(420,'椽列间距；拓扑变化重运行脚本'), 'RoofThickness':(80,'瓦面示意厚度'), 'WallThickness':(400,'围护示意厚度'), 'SideLean':(45,'固定柱头坐标，柱脚向外偏移；D级侧脚候选'), 'RiseAtCorner':(0,'逐柱生起数据未取得；默认0，不擅加统一90毫米'), 'GableOverhang':(300,'镇国寺歇山出际暂拟；独乐寺不使用'), 'RoofFold':(100,'上段檩位下折暂拟'), 'OutputScale':(.02,'默认1:50输出缩尺，与历史尺寸独立')}
  for key,(v,desc) in assumptions.items():params[key]=p(v,desc,'PROJECT','首版补足规则；模型与网页明确D',status='schematic' if key in ['RoofThickness','WallThickness','OutputScale'] else 'inferred',unit='ratio' if key=='OutputScale' else 'mm')
  versions.append(dict(id=variant,name=('测绘转引研究基线' if not ideal else '2024足材解释版' if zg else '2023大尺解释版'),revision='0.2.0',status='v0.2逐件整改研究候选 · 含推断/未加工节点',basis=paper,parameters=params,notes=['规整柱网，非逐柱现状点云；RECORD不等于本项目实测。','结构类型有资料依据；细部轮廓、屋角和多数接头仍为D级推断。']))
 allv=[v['id'] for v in versions]
 gaps=[]
 def gap(i,state,title,scope,completion,source,locator,alternative):gaps.append(dict(id=case+'-'+i,status=state,title=title,scope=scope,completion=completion,source=source,locator=locator,alternative=alternative,versions=allv))
 gap('G01','not_acquired','核心测绘专著未取得整书','逐件截面、完整屋角、轴位及隐藏节点','使用已读论文转引与图线，逐项标注A转引/B/C/D',case+'-2013' if zg else 'DL-2007','上述来源状态','取得原书原图逐项替换，不将目录当作尺寸')
 gap('G02','not_acquired','隐蔽榫卯和完整支承加工待核','铺作、长昂尾、梁檩交口、柱头接头','保持未加工交叠并报告，不自动消碰冒称历史榫卯','PROJECT','本轮实际资料覆盖','取得节点详图或现场核验后另修')
 gap('G03','inferred','重复截面、曲线与空间定位补足','月梁卷杀、侧脚生起、屋角构件、细分檩位和椽列','参数化专用研究模型；每件保留D级属性','PROJECT','首版几何规则','逐件测绘替换统一截面与规则')
 gap('G04','schematic','砖瓦围护及细部简化','墙、台基、瓦面、脊饰及门窗细节','仅体量与基本位置；不制作彩塑壁画','PROJECT','用户批准范围','后续另定细化范围')
 if zg:
  gap('G05','explicit_gap','原始地面标高不明，柱高可能有较大误差','柱高3420约数；足材11M或11.5M的竞争解释','RECORD保留3420约数，ZUCAI依作者暂取11M；11.5M登记替代解释','ZG-2024','印刷54页§2.4.1','地面/柱底与柱础证据核实后再决定；不消除原文不确定性')
  gap('G06','inferred','主梁、丁栿与歇山山面关系未获全套原图','六椽明/草栿、四椽栿、平梁、丁栿、递角与山面支承','局部原测转引与实拍核对后做D级规整结构候选','ZG-PURLIN','PDF18图16/照片4；实拍原图','2013全套梁架图与屋角详图')
 else:
  gap('G05','not_acquired','2013/2014榫卯与主梁新发现原文待取得','主梁是否及如何分段、与内柱的连接方式','本版保持完整梁包络并以中柱支点表达；不采二手对接梁说法','DL-JOINT','仅书目已核，未读正文','取得原文后建立节点候选，保留当前解释对照')
  gap('G06','inferred','屋角与纵向端部仅按图8–9关系补足','角梁、山面梁架、出际与椽列','按庑殿几何建立D级候选，与歇山镇国寺分开','DL-2023','图8–9理想剖面与底图来源','独立山门专著逐件详图')
 cfg=dict(schemaVersion=2,id='BLD-'+case,name='镇国寺万佛殿' if zg else '独乐寺山门',topic='整体建筑复原',assetClass='专用模型',coordinate='X面阔向东；Y进深向北、前檐Y负；Z向上；模型网格号非历史测绘轴号',geometryScope='三间三进·单檐歇山·12根外柱·无内柱' if zg else '三间两进·单檐四阿·分心槽·12柱研究布局',historicalState='规整研究解释；非现状点云、非落成原状认证',relatedAssembly='ASM-006' if zg else 'ASM-007',sources=SOURCES[case],variants=versions,gaps=gaps,statusLabels=LABELS,evidenceGrades={'A':'文献实测转引/约数','B':'作者研究解释','C':'图线/换算推导','D':'本项目补足/示意'},defaultVariant=allv[0],sectionLabel='剖切：隐藏东半部')
 dump(ROOT/'data/buildings'/(case+'.json'),cfg)
 text=f"# {cfg['id']} · {cfg['name']}整殿研究\n\n{cfg['geometryScope']}。{cfg['historicalState']}。现有{cfg['relatedAssembly']}只作为关联资料，不直接认证全殿适用性，不修改既有源件或生产接口。\n\n## 版本\n\n"+'\n'.join(f"- {v['id']}：{v['name']}。RECORD保留转引来源属性；未取得原书部分不提升证据。" for v in versions)+"\n\n## 来源与取得状态\n\n"+'\n'.join(f"- [{s['id']} {s['title']}]({s['url']})：{s['status']}；{s['locator']}。" for s in cfg['sources'])+"\n\n## 缺口与补足\n\n"+'\n'.join(f"- {g['id']}【{LABELS[g['status']]}】{g['title']}：{g['completion']}；替代解释/下一步：{g['alternative']}。" for g in gaps)+"\n\n全部默认值、单位、定位、等级与有效范围见data/buildings/"+case+".json。原文PDF仅在忽略的tmp/pdfs中研究，不分发版权整书。照片只登记出处，不分发。每个构件的尺寸、轮廓、位置和连接分别记录；未加工交口不作加工或承载依据。\n"
 (ROOT/'docs/buildings'/(case+'.md')).write_text(text)
 with (ROOT/'docs/buildings'/(case+'.md')).open('a') as f:
  f.write('\n## v0.2整改与边界\n\n旧v0.1源、参数及报告保存在archives/buildings/v0.1；网页可切换旧版和同资料整改前后对照。旧版已知有铺作断开、错误朝向和标高基准混用，不能以其旧检查宣称构造正确。\n\n新模型铺作逐件编号，连续扶壁按柱间分段并共享端面；隐刻与连续枋合并表达，不重复叠加独立慢栱。复用既有案例尺寸及原生斗/栱族构形原则，标准共享源、生产件保持只读。坐斗槽深、栱卷杀、补间精确层高、长昂斜率及角部汇交均为D级候选。原生族参数及每件配方、公式和值见members.json的bracket_recipe与properties.localDimensions。\n\n以柱头坐标控制跨度，柱脚侧脚D级独立；生起无逐柱数据默认0。柱头水平截口为研究加工解释。整改核查对向水平接触面，侧碰/交叠/空隙分别列出；未加工交口不得称作传统榫卯。各段椽料附加2倍半径的D级研究备料搭接，净支点间距与料长分开，端部局部支承不等于加工或结构合格。\n')
  f.write('镇国寺保留六椽对应的脊/上平/下平/橑檐槫序列，撤去首版在檐柱缝上无据添加的檩；檐椽支点跨度仍联系4.5M外跳+5.5M里跳。文献给补间错层关系，具体坐斗/华栱起点和内部层高仍为D级，不宣称已取得原测图。\n' if zg else '独乐寺铺作层高包含替木与檩，檩上皮/下皮/中心分开；山面椽与示意瓦面同样按檩位分段折坡。当前截椽布置所需上段承椽材新增为D级候选：原图未取得，几何补足不能证明实物确有此独立构件。\n')
 return cfg
if __name__=='__main__':
 for case in ['ZG','DL']:
  cfg=make(case)
  for v in cfg['variants']:
   assert all(p['value']>=0 and p['grade'] in 'ABCD' and p['status'] in LABELS for p in v['parameters'].values())
  print(case,len(cfg['sources']),'sources',len(cfg['variants']),'variants')
