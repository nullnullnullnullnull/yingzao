# FreeCAD 模型库

模型版本：0.1.0。当前为可展示、可编辑的首轮研究成果，尚未完成历史形制定稿或打印验证。

## 模型索引

| ID | 对象 | 类别 | 构件卡与源文件 |
| --- | --- | --- | --- |
| REF-001 | 材截面样块 | 专用研究示意物 | [构件卡](REF-001/README.md) · [FreeCAD](REF-001/REF-001.FCStd) |
| REF-002 | 栔截面样块 | 专用研究示意物 | [构件卡](REF-002/README.md) · [FreeCAD](REF-002/REF-002.FCStd) |
| REF-003 | 足材高度关系示意 | 专用研究示意物 | [构件卡](REF-003/README.md) · [FreeCAD](REF-003/REF-003.FCStd) |
| DOU-001 | 散枓 | 可复用标准构件草模 | [构件卡](DOU-001/README.md) · [FreeCAD](DOU-001/DOU-001.FCStd) |
| DOU-002 | 齐心枓 | 可复用标准构件草模 | [构件卡](DOU-002/README.md) · [FreeCAD](DOU-002/DOU-002.FCStd) |
| DOU-003 | 交互枓 | 可复用标准构件草模 | [构件卡](DOU-003/README.md) · [FreeCAD](DOU-003/DOU-003.FCStd) |
| DOU-004 | 栌枓 | 可复用标准构件草模 | [构件卡](DOU-004/README.md) · [FreeCAD](DOU-004/DOU-004.FCStd) |
| GONG-001 | 华栱 | 可复用标准构件草模 | [构件卡](GONG-001/README.md) · [FreeCAD](GONG-001/GONG-001.FCStd) |
| GONG-002 | 泥道栱 | 可复用标准构件草模 | [构件卡](GONG-002/README.md) · [FreeCAD](GONG-002/GONG-002.FCStd) |
| GONG-003 | 瓜子栱 | 可复用标准构件草模 | [构件卡](GONG-003/README.md) · [FreeCAD](GONG-003/GONG-003.FCStd) |
| GONG-004 | 令栱 | 可复用标准构件草模 | [构件卡](GONG-004/README.md) · [FreeCAD](GONG-004/GONG-004.FCStd) |
| GONG-005 | 慢栱 | 可复用标准构件草模 | [构件卡](GONG-005/README.md) · [FreeCAD](GONG-005/GONG-005.FCStd) |

## 后续专用模型

下列为 ASM-001 斗口跳研究装配补充的专用模型，不属于首轮12个基础对象：

| ID | 名称 | 说明 |
| --- | --- | --- |
| SP-001 | 单头华栱研究变体 | [构件卡与源文件](SP-001/README.md) |
| SP-002 | 暗栔样段 | [构件卡与源文件](SP-002/README.md) |
| SP-003 | 上承方材样段 | [构件卡与源文件](SP-003/README.md) |

整组装配见 [ASM-001](../assemblies/ASM-001/README.md)。

## 查看与修改模型

在 FreeCAD 打开 `.FCStd` 文件，使用“适合全部”查看。模型树保留原生草图、放样、拉伸及布尔运算；仅最终结果设为可见。

选择 `Params` 查看参数。`MmPerFen` 控制输出尺度；长宽高、槽口、收杀等参数均通过表达式驱动特征。修改后重计算，检查无错误再导出。`RollCount` 决定草图拓扑，在单个源模型中只读；不同栱类型分别建文件。

参数的含义、默认值、依据、可用范围和推定内容见各构件卡。S / M 是展示尺度，不是八等材的历史尺寸规格；当前未交付完整历史材等规格表。

## 阶段展示

- [首轮模型总览](../previews/overview.png)。
- 各件有等轴图与三视图，链接见构件卡；图像由 FreeCAD 生成的几何投影绘制，不是正式尺寸工程图。
- FreeCAD 源文件可旋转查看；STEP / STL 是相同版本的展示导出，均未打印验证。
- 首轮基础批次为独立构件及比例示意；后续 [ASM-001](../assemblies/ASM-001/README.md) 已提供总装和分层展示。

## 复现生成

本机已验证 FreeCAD 1.1.4 的内置 Python 3.11 环境：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_models.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/validate_models.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/make_overview.py
```

也可只重建指定对象：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_models.py --only DOU-001
```

从项目根目录运行；数据来源为 [参数与证据配置](../data/components.json)。脚本通过 FreeCAD 创建所有 3D 几何，不需要安装其他 CAD 内核或插件；保存后的源模型不依赖 Python 几何代理即可修改尺寸。

若安装路径不同，通过环境变量 `YINGZAO_FREECAD_LIB` 指向对应 FreeCAD 库目录，并使用能够加载该 FreeCAD 的 Python。生成过程覆盖同 ID 的输出，应先确认待保留的手工修改已经保存或提交。

当前构建走纯 FreeCAD App 接口，避开本机离屏 GUI 的退出崩溃；可见性通过原生 `Visibility` 属性保存。图像绘制使用随 FreeCAD 提供的 Matplotlib，只读取 FreeCAD 的几何数据。

验证报告见 [生成验证](../reports/validation.json) 与 [独立重开验证](../reports/independent-validation.json)。后者另外检查长度参数修改、最终对象可见性及 STEP/STL 一致性。报告记录实际运行版本，不把几何有效性检查等同于历史复原或实物验证。

## 第二批：昂、耍头与附属构件

以下6件均有参数、FreeCAD原生特征、STEP/STL及四视图。头段为局部研究件；FG-001为特定建筑专用轮廓，不能视为完整榫卯复原。

| ID | 名称 | 体系与范围 |
| --- | --- | --- |
| [ANG-001](ANG-001/README.md) | 批竹下昂头段 | 宋式条文研究 / 营造法式；头段局部，非完整构件 |
| [ANG-002](ANG-002/README.md) | 琴面下昂头段 | 宋式条文研究 / 营造法式；头段局部，非完整构件 |
| [ACC-001](ACC-001/README.md) | 耍头出头段 | 宋式条文研究 / 营造法式；头段局部，非完整构件 |
| [ACC-002](ACC-002/README.md) | 华头子前端 | 宋式条文研究 / 营造法式；头段局部，非完整构件 |
| [ACC-003](ACC-003/README.md) | 昂栓·四铺作长度选例 | 宋式条文研究 / 营造法式；四铺作长度选例 |
| [FG-001](FG-001/README.md) | 奉国寺补间下层华头子·主体轮廓 | 辽代建筑实测 / 奉国寺；特定建筑主体轮廓，缺少细部 |

![第二批研究总览](../previews/advanced-overview.png)

复现：用 FreeCAD 内置 Python 运行 `scripts/build_advanced.py`，再运行 `scripts/validate_advanced.py`。验证只在内存修改参数，不覆盖保存的默认规格。可用参数检查点见各构件卡与 [独立报告](../reports/advanced-independent-validation.json)。昂栓提供宽4与5材分两规格；其余头段形制参数变化属于研究检查，不认定为新的历史规格。该批交付时上昂与靴楔待建的原因见 [研究记录](../docs/advanced-components.md)。

## 上昂—靴楔节点补齐

- [ANG-003 五铺作节点上昂](ANG-003/README.md) 与 [ACC-004 五铺作节点靴楔](ACC-004/README.md)：专用于ASM-002，参数化的加工研究模型，均有FCStd/STEP/STL及四视图。
- [ASM-002 五铺作上昂—靴楔局部节点](../assemblies/ASM-002/README.md)：复用3种枓栱，5实例支承链；原生FreeCAD总装、分层、BOM及依赖验证。
- [节点选型与解释](../docs/assemblies/upper-ang-node.md)：已对照卷三十图样；本件不是完整五铺作复原。

## 复杂铺作参数模板

本轮新增19个原生参数模板。装配下载保留加工树，单独模板不含现场交口；逐实例STL才是装配中加工后的形状。

| ID | 名称 | 类别 |
| --- | --- | --- |
| [GONG-101](GONG-101/README.md) | 补间单材华栱 | 标准构件 |
| [GONG-102](GONG-102/README.md) | 第二抄长身华栱 | 标准构件 |
| [COM-001](COM-001/README.md) | 外华头子内华栱·120 | 专用模型 |
| [COM-002](COM-002/README.md) | 外华头子内华栱·172 | 专用模型 |
| [ANG-105](ANG-105/README.md) | 长身下昂·120 | 专用模型 |
| [ANG-106A](ANG-106A/README.md) | 长身下昂·240 | 专用模型 |
| [ANG-106B](ANG-106B/README.md) | 长身下昂·150 | 专用模型 |
| [ANG-107A](ANG-107A/README.md) | 长身下昂·270 | 专用模型 |
| [ANG-107B](ANG-107B/README.md) | 长身下昂·170 | 专用模型 |
| [ACC-101](ACC-101/README.md) | 带内接尾的耍头 | 专用模型 |
| [PIN-105](PIN-105/README.md) | 昂栓·80 | 标准构件 |
| [PIN-106](PIN-106/README.md) | 昂栓·95 | 标准构件 |
| [PIN-107](PIN-107/README.md) | 昂栓·115 | 标准构件 |
| [CHEN-101](CHEN-101/README.md) | 足材衬方头·90 | 标准构件 |
| [CHEN-102](CHEN-102/README.md) | 足材衬方头·120 | 标准构件 |
| [TIE-101](TIE-101/README.md) | 暗栔·46 | 标准构件 |
| [TIE-102](TIE-102/README.md) | 暗栔·76 | 标准构件 |
| [TIE-103](TIE-103/README.md) | 暗栔·48 | 专用模型 |
| [FANG-101](FANG-101/README.md) | 上承方材展示段 | 专用模型 |

模板先运行 `scripts/build_complex.py --parts`；再按组运行构建与独立验证。详见 [复杂斗拱研究](../docs/assemblies/complex-dougong.md)。

## 四处古建模型与建筑尺寸规格

新增53个：ZG为镇国寺、DL为独乐寺山门、BG为保国寺、FG为佛光寺东大殿（FG-001为既有奉国寺单件，勿混淆）。实物毫米、默认1:20，另验1:10。后续已将45件合并为共享研究形制的建筑尺寸规格，保留8个耍头包络与辅助承压模型；编号和原始尺寸证据保留。共享源为[直方材](templates/STD-TIMBER/README.md)与[矩形双向槽斗](templates/STD-DOU-CROSS/README.md)，详见[合并约定](../docs/shared-templates.md)。

- [镇国寺万佛殿](../docs/cases/ZG.md)：[ZG-ROOT](ZG-ROOT/README.md)、[ZG-SMALL](ZG-SMALL/README.md)、[ZG-HUA1](ZG-HUA1/README.md)、[ZG-HUA2](ZG-HUA2/README.md)、[ZG-MUD](ZG-MUD/README.md)、[ZG-SLOW](ZG-SLOW/README.md)、[ZG-LING](ZG-LING/README.md)、[ZG-HUAHEAD](ZG-HUAHEAD/README.md)、[ZG-FANG](ZG-FANG/README.md)、[ZG-TI](ZG-TI/README.md)、[ZG-SHUA](ZG-SHUA/README.md)、[ZG-SUPPORT](ZG-SUPPORT/README.md)、[ZG-ANG1](ZG-ANG1/README.md)、[ZG-ANG2](ZG-ANG2/README.md)。
- [独乐寺山门](../docs/cases/DL.md)：[DL-ROOT](DL-ROOT/README.md)、[DL-SMALL](DL-SMALL/README.md)、[DL-HUA1](DL-HUA1/README.md)、[DL-HUA2](DL-HUA2/README.md)、[DL-MUD](DL-MUD/README.md)、[DL-SLOW](DL-SLOW/README.md)、[DL-LING](DL-LING/README.md)、[DL-FANG](DL-FANG/README.md)、[DL-TI](DL-TI/README.md)、[DL-SHUA](DL-SHUA/README.md)、[DL-SUPPORT](DL-SUPPORT/README.md)。
- [保国寺大殿](../docs/cases/BG.md)：[BG-ROOT](BG-ROOT/README.md)、[BG-SMALL](BG-SMALL/README.md)、[BG-HUA1](BG-HUA1/README.md)、[BG-HUA2](BG-HUA2/README.md)、[BG-MUD](BG-MUD/README.md)、[BG-SLOW](BG-SLOW/README.md)、[BG-LING](BG-LING/README.md)、[BG-HUAHEAD](BG-HUAHEAD/README.md)、[BG-FANG](BG-FANG/README.md)、[BG-TI](BG-TI/README.md)、[BG-SHUA](BG-SHUA/README.md)、[BG-SUPPORT](BG-SUPPORT/README.md)、[BG-ANG1](BG-ANG1/README.md)、[BG-ANG2](BG-ANG2/README.md)。
- [佛光寺东大殿](../docs/cases/FG.md)：[FG-ROOT](FG-ROOT/README.md)、[FG-SMALL](FG-SMALL/README.md)、[FG-HUA1](FG-HUA1/README.md)、[FG-HUA2](FG-HUA2/README.md)、[FG-MUD](FG-MUD/README.md)、[FG-SLOW](FG-SLOW/README.md)、[FG-LING](FG-LING/README.md)、[FG-HUAHEAD](FG-HUAHEAD/README.md)、[FG-FANG](FG-FANG/README.md)、[FG-TI](FG-TI/README.md)、[FG-SHUA](FG-SHUA/README.md)、[FG-SUPPORT](FG-SUPPORT/README.md)、[FG-ANG1](FG-ANG1/README.md)、[FG-ANG2](FG-ANG2/README.md)。
