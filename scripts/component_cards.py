"""Metadata-only component cards. No CAD, registry or candidate files are written.

Only the managed region is regenerated; local notes outside it are retained.
Legacy cards require an explicit one-time conversion, with their supplementary
sections carried into a clearly labelled historical notes region.
"""
import argparse,json,re
from pathlib import Path
from workflow_metadata import validate_spec,validate_historic
ROOT=Path(__file__).resolve().parents[1]
BEGIN='<!-- BEGIN GENERATED COMPONENT CARD -->'
END='<!-- END GENERATED COMPONENT CARD -->'
BASE_HEADINGS={'参数与规格','轴向','推定与省略','输出与检查','解释与省略'}

def cell(value):return str(value).replace('|','\\|').replace('\n','<br>')

def render_card(spec,root=ROOT):
 validate_spec(spec,root);ident=spec['id'];shared=spec.get('shared_template');role=spec.get('object_role','component_research')
 lines=[f"# {ident} {spec['name']}",'',f"资产类别：{spec['asset_class']}；对象角色：{role}；版本：{spec.get('version','0.1.0')}。",'',f"状态：{spec.get('status','研究草模')}。所有几何及装配来自FreeCAD，未实物打印验证。",'',f"几何范围：{spec.get('geometry_scope','未加工构件研究')}。",f"证据范围：{spec.get('evidence_scope',shared.get('evidence_scope','证据及假设独立保留；共享几何不构成历史形制定稿') if shared else '详见逐项参数与假设')}。",f"默认生产资格：{spec.get('manufacturing_role','component_trial')}；生产补偿按装配实例，不在原参数中添加。",'']
 if shared:
  lines += ['## 共享形制与独立规格','',f"形制：{shared['id']}；规格身份：{shared['role']}；参考规格：{shared['default_spec']}。",f"[共享源](../../{shared['source']})。使用FreeCAD原生Tracking链接，Params保留独立规格；交付须包含共享源依赖。",'几何族、建筑尺寸与输出缩尺分别管理。修改共享源后重建规格、复检受影响装配和生产接口，禁止沿用旧面编号。','']
  if shared['id'] in ['STD-DOU-CROSS','STD-DOU-LOBED']:lines+=['矩形斗支持独立底面长宽；DOU-004的InsetFen仍适配两个方向相同收分。瓜瓣拓扑与凹入比例属于研究假设，详见形状控制及共享源说明。','']
  if shared['id'] in ['STD-GONG-FLAT','STD-HUAHEAD-FRONT']:lines+=['平顶TipHeight随Height；非对称前段Length由Rear+Front驱动，Rear保留有符号坐标含义。','']
 if role=='relationship_proxy':lines+=['此件为关系辅助对象，不是真实梁架、历史标准构件或打印夹具；不进入默认生产。','']
 if role=='envelope':lines+=['原包络保留；D级候选独立建模，不代表完整历史形制，不自动加入生产。候选状态与接触限制见[问题台账](../../docs/open-issues.md)。','']
 lines += ['## 参数、依据与适用范围','',spec.get('scale_note','输出尺度与历史材等分别记录；本轮检查范围见源模型及验证报告。'),'','| 参数 | 默认值 | 单位 | 含义 / 依据 |','| --- | --- | --- | --- |']
 for name,meta in {**spec['parameters'],**spec.get('shape_controls',{})}.items():lines.append('| '+' | '.join(cell(v) for v in [name,meta['value'],meta['unit'],meta['description']])+' |')
 lines+=['','在FreeCAD Params修改并重计算；仅承诺已记录规格与检查点，不认证任意参数组合。几何调整需重新导出并核对装配。', '',f"依据：{spec['evidence']}；定位：{spec['source_pages']}。",'']
 for reference in spec.get('source_references',[]):lines.append(f"- [{reference['title']}]({reference['url']})")
 if spec.get('axes'):lines+=['','## 轴向','',spec['axes']]
 lines+=['','## 假设与待核项','']+['- '+note for note in spec['assumptions']]
 lines+=['','## 源件与研究输出','',f"[FreeCAD]({ident}.FCStd) · [STEP](../../exports/{ident}/{ident}.step) · [STL](../../exports/{ident}/{ident}.stl) · [预览](../../previews/{ident}/views.png)",'源件为研究模板；实际交口与逐件生产输出属于相应装配，不以模板STL代替加工件。', '分类以当前data登记为准；保留的旧CAD元数据为历史快照，重新建模时写入当前分类。']
 if ident.split('-')[0] in ['ZG','DL','BG','FG']:
  lines+=['',f"[案例证据](../../docs/cases/{ident.split('-')[0]}.md) · [角色与候选边界](../../docs/envelopes-and-proxies.md)"]
 return '\n'.join(lines)+'\n'

def plan_card(spec,root=ROOT,migrate_legacy=False):
 root=Path(root);path=root/'models'/spec['id']/'README.md';body=render_card(spec,root)
 old=path.read_text() if path.exists() else ''
 if BEGIN in old or END in old:
  if old.count(BEGIN)!=1 or old.count(END)!=1 or old.index(BEGIN)>old.index(END):raise ValueError(str(path)+': invalid managed card markers')
  before,tail=old.split(BEGIN);_,after=tail.split(END)
  return before+BEGIN+'\n'+body+END+after
 if old and not migrate_legacy:raise ValueError(str(path)+': legacy card; run component_cards.py --migrate-legacy before rebuilding')
 notes=''
 if old:
  # Supplementary migration/role notes are preserved verbatim, labelled as history.
  sections=re.split(r'(?m)(?=^## )',old)
  notes='\n'.join(section.rstrip() for section in sections if section.startswith('## ') and section.splitlines()[0][3:] not in BASE_HEADINGS)
 suffix='\n\n## 项目补记（手工维护）\n\n此区在日常生成时保留；请在生成标记以外添加说明。\n'
 if notes:suffix+='\n<details>\n<summary>历史迁移补记（保留原文，当前分类及形制以上方登记为准）</summary>\n\n'+notes+'\n\n</details>\n'
 return BEGIN+'\n'+body+END+suffix

def write_card(spec,root=ROOT,migrate_legacy=False):
 text=plan_card(spec,root,migrate_legacy);path=Path(root)/'models'/spec['id']/'README.md';path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists() or path.read_text()!=text:path.write_text(text)
 return text

def refresh(root=ROOT,migrate_legacy=False):
 specs=validate_historic(root)
 for name in ['components.json','complex-components.json']:
  specs += [s for s in json.loads((Path(root)/'data'/name).read_text()) if s.get('shared_template')]
 # Preflight every card before the first write: malformed metadata cannot cause
 # a partial batch followed by legacy fallback.
 plans=[(s,plan_card(s,root,migrate_legacy)) for s in specs]
 for spec,text in plans:
  path=Path(root)/'models'/spec['id']/'README.md';path.parent.mkdir(parents=True,exist_ok=True)
  if not path.exists() or path.read_text()!=text:path.write_text(text)
 return len(plans)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description='Refresh historic/shared cards only; never rebuild CAD');parser.add_argument('--migrate-legacy',action='store_true');args=parser.parse_args()
 try:print('Refreshed cards:',refresh(migrate_legacy=args.migrate_legacy))
 except ValueError as error:parser.error(str(error))
