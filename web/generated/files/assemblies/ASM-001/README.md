# ASM-001 斗口跳研究装配

版本：0.1.0。工具：FreeCAD 1.1.4。状态：数字研究装配；历史细部未定稿，未打印验证。

依据《营造法式》卷十七的斗口跳构件清单，结合卷四“斗口跳以令栱替代泥道栱”的条文建立。出处、原文扫描页及推定边界见 [选型与核验记录](../../docs/assemblies/doukou-tiao-research.md)。本件不是现存建筑测绘复原，也不将斗口跳等同于四铺作。

## 打开与展示

- [总装 FreeCAD 源文件](ASM-001.FCStd)。
- [分层爆炸 FreeCAD 源文件](ASM-001-exploded.FCStd)。
- [整体 STEP](ASM-001.step)，保留10个实体，用于交换查看。
- [BOM 与源文件校验值](bom.json)。

![总装与三视图](../../previews/ASM-001/assembled.png)

![分层爆炸展示](../../previews/ASM-001/exploded.png)

FreeCAD 文件使用原生 `Assembly::AssemblyObject` 和跨文件 `App::Link` 实例，真正引用模型库中的源文件。移动或分享时保留项目目录结构，不能只拷贝装配文件而遗漏 `models/` 中的源件。

在 FreeCAD 打开后“适合全部”查看，选择 `Layout` 修改 `MmPerFen` 调整展示尺度；`ExplodeFen=0` 为总装，`18` 为当前分层展示。其余定位采用材分表达式，并从通用件参数引用层高。分层仅帮助理解构件关系，不代替实物装配工艺。

## 构件清单

| ID | 名称 / 用途 | 数量 | 资产类别 | 源件说明 |
| --- | --- | --- | --- | --- |
| DOU-004 | 栌枓 | 1 | 可复用标准构件草模 | [构件卡](../../models/DOU-004/README.md) |
| GONG-004 | 令栱，斗口跳中替代泥道栱 | 1 | 可复用标准构件草模 | [构件卡](../../models/GONG-004/README.md) |
| DOU-001 | 两端散枓 | 2 | 可复用标准构件草模 | [构件卡](../../models/DOU-001/README.md) |
| DOU-003 | 外跳交互枓 | 1 | 可复用标准构件草模 | [构件卡](../../models/DOU-003/README.md) |
| SP-001 | 单头华栱研究变体 | 1 | 专用模型 | [构件卡](../../models/SP-001/README.md) |
| SP-002 | 暗栔样段 | 2 | 专用模型 | [构件卡](../../models/SP-002/README.md) |
| SP-003 | 柱头方、撩檐方展示样段 | 2 | 专用模型 | [构件卡](../../models/SP-003/README.md) |

合计7种源件、10个实例，其中通用件5个实例、专用件5个实例。原文清单对应8个实例；另加2个上承方材样段用于解释承接关系。

## 尺度与定位

X 为外出跳方向、Y 沿建筑面、Z 向上。默认2 mm/材分的总外包尺寸为 **110 × 192 × 108 mm**。1 mm/材分时为55 × 96 × 54 mm；这两种是展示尺度，不是历史材等。

静态位置由原生表达式驱动；未建立运动关节。子荫在 SP-001 中补入，解决华栱与令栱的8材分交口配合。外跳斗心、单头华栱内端、暗栔和方材样段长度仍是本研究装配明确记录的假设。

## 验证与限制

- [生成验证报告](../../reports/ASM-001-validation.json)：两种尺度的实例有效性、45对零件干涉和接触图检查。
- [独立验证报告](../../reports/ASM-001-independent-validation.json)：重新打开后验证两种尺度、10组水平支承接触面、整体 STEP、分层文件还原及目录迁移后的相对链接。
- 总装中无超过 `1e-6 mm³` 的相交体积，全部实例通过接触关系连到栌枓；指定支承节点有正接触面积。上述为几何检查，不是承载试验。
- 现有枓类的欹凹、隔口包耳以及栱的卷杀研究假设继续保留。数字装配完成不代表完整历史形制已定稿。
- 专用件导出位于各自 `exports/SP-xxx/`，通用件继续使用模型库导出；均未加入打印公差或进行实物试打。

## 复现

从项目根目录运行：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_doukou.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/validate_doukou.py
```

配置见 [ASM-001.json](../../data/assemblies/ASM-001.json)。构建会更新3种专用件、装配、BOM及展示输出；不会改写原有通用件。FreeCAD 环境路径的约定与 [基础模型库](../../models/README.md) 一致。
