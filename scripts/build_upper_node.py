"""Build ASM-002 from saved FreeCAD components and native external links."""
from collections import Counter
import hashlib
import json
from build_models import App, Part, ROOT, render
from build_doukou import loaded, layout_property, export_step
import AssemblyApp

IDENT='ASM-002'
OUT=ROOT/'assemblies'/IDENT


def main():
    cfg=json.loads((ROOT/'data/assemblies'/f'{IDENT}.json').read_text())
    OUT.mkdir(parents=True,exist_ok=True)
    sources={part:loaded(part) for part in sorted({i['part'] for i in cfg['instances']})}
    doc=App.newDocument('ASM_002');doc.Label=cfg['name'];doc.saveAs(str(OUT/f'{IDENT}.FCStd'))
    root=doc.addObject('Assembly::AssemblyObject','Assembly');root.Type='Assembly';root.Label=cfg['name']
    layout=doc.addObject('App::FeaturePython','Layout')
    for name,value in [('MmPerFen',2),('ExplodeFen',0)]:layout_property(layout,name,value)
    ang=sources['ANG-003'][0];upper=sources['DOU-002'][0]
    for name in ['FirstJumpFen','UpperCentreFen','SeatLevelFen']:
        layout_property(layout,name,expression=f'{ang.Name}#Params.{name}')
    layout_property(layout,'UpperDouSeatFen',expression=f'{upper.Name}#Params.HeightFen-{upper.Name}#Params.SlotDepthFen')
    # Documentary system height is intentionally not used to resize this fragment.
    layout_property(layout,'DocumentarySystemHeightFen',99)
    layout.setEditorMode('DocumentarySystemHeightFen',1)
    links=[]
    for item in cfg['instances']:
        source,result=sources[item['part']]
        link=root.newObject('App::Link',item['id']);link.setLink(result);link.LinkTransform=True;link.Label=item['name']
        link.LinkPlacement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,0,1),item['rotation_z']))
        link.setExpression('Scale',f'Layout.MmPerFen/{source.Name}#Params.MmPerFen')
        for axis in ['x','y','z']:
            e=item[axis]
            if axis=='z':e=f'({e})+Layout.ExplodeFen*{item["layer"]}'
            link.setExpression(f'LinkPlacement.Base.{axis}',f'({e})*Layout.MmPerFen')
        links.append(link)
    doc.recompute()
    assert all(l.Shape.isValid() and len(l.Shape.Solids)==1 for l in links)
    doc.save()
    joined=Part.makeCompound([l.Shape for l in links]);export_step(joined,OUT/f'{IDENT}.step')
    preview=ROOT/'previews'/IDENT;preview.mkdir(parents=True,exist_ok=True)
    render(joined,preview/'assembled.png','ASM-002 | Upper-ang and shoe wedge | LOCAL RESEARCH NODE')
    layout.ExplodeFen=cfg['exploded_step_fen'];doc.recompute()
    render(Part.makeCompound([l.Shape for l in links]),preview/'exploded.png','ASM-002 | Exploded support chain | 2 mm/fen')
    doc.saveAs(str(OUT/f'{IDENT}-exploded.FCStd'))
    bom=[]
    for part,count in Counter(i['part'] for i in cfg['instances']).items():
        path=ROOT/'models'/part/f'{part}.FCStd'
        bom.append(dict(part=part,quantity=count,**{'class':'special' if part in ['ANG-003','ACC-004'] else 'standard'},source=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),instances=[i['id'] for i in cfg['instances'] if i['part']==part]))
    (OUT/'bom.json').write_text(json.dumps(bom,ensure_ascii=False,indent=2)+'\n')
    (OUT/'README.md').write_text('''# ASM-002 五铺作上昂—靴楔局部节点

版本0.1.0；FreeCAD原生装配，5种源件/5个实例，尚未打印验证。

[总装](ASM-002.FCStd) · [分层](ASM-002-exploded.FCStd) · [STEP](ASM-002.step) · [BOM](bom.json)

[选型、扫描与尺寸依据](../../docs/assemblies/upper-ang-node.md) · [独立验证](../../reports/ASM-002-independent-validation.json)

来源为卷三十五铺作上昂侧样。只包含下承交互枓、三瓣靴楔、节点上昂、上承齐心枓及横令栱的局部支承链。第一跳25、第二跳22材分；不代表完整五铺作，也不以本模型包络冒充五材四栔的完整高度。

## 使用与参数

保留目录结构，在FreeCAD打开总装；Assembly下是原生App::Link，源件位于../../models。Layout.MmPerFen控制展示尺度（默认2，另验1），Layout.ExplodeFen控制分层（总装0、分层18）；位置通过表达式关联源件尺寸。

上昂ANG-003、靴楔ACC-004独立可编辑，Params中RiseFen/RunFen控制研究斜度。两件共享出跳、斜率与标高参数必须同步修改，然后重计算源件和装配，再运行独立检查。派生尺寸为只读表达式；没有脚本代理几何。

两种输出缩尺及RiseFen=25/30的检查，不等于认证任意形制。下承枓、上承枓、令栱继承原件的研究草模限制。

## 研究边界

- 45°斜度、头部平承面加工、后尾过柱心6及三瓣折线属于解释参数；不宣告宋式通用斜度和定长。
- 下承枓以下的华栱、重栱、外跳、平棊方和柱心实际榫卯未建。本节点上昂后端为局部截取。
- 接触检查含斜面正面积及零正体积穿插；只说明几何配合，不说明木作锁定、承载或抗倾覆已经成立。
- 没有打印补偿和实物验证。

![总装](../../previews/ASM-002/assembled.png)
![分层](../../previews/ASM-002/exploded.png)

复现：FreeCAD内置Python运行scripts/build_advanced.py --only ANG-003 ACC-004，再运行scripts/build_upper_node.py、scripts/validate_upper_node.py，最后scripts/export_web.py。
''')
    for name in list(App.listDocuments()):App.closeDocument(name)
    print('BUILT ASM-002: 5 native linked instances',flush=True)


if __name__=='__main__':main()
