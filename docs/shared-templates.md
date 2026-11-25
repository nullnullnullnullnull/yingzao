# 共享形制与建筑尺寸规格

当前第二轮：45个建筑规格＋2个通用默认规格，共用七套原生形制。矩形斗已支持独立底面长宽；原等收分约束只保留在DOU-004的InsetFen适配。详见[第二轮方案与验收](shared-templates-round-two.md)。以下第一轮记录保留为历史说明，不是当前矩形斗接口。

## 第一轮记录

本轮只合并已确认几何等价的12个案例模板：四案FANG/TI共8件，以及ZG-ROOT、ZG-SMALL、FG-ROOT、FG-SMALL。其他41个案例模板保留。DOU-004、CHEN-101这两个既有通用默认规格也接入同一共享源，避免另留一套相同几何。

## 资产组织

- `models/templates/STD-TIMBER/STD-TIMBER.FCStd`：共享直方材原生Box特征。
- `models/templates/STD-DOU-CROSS/STD-DOU-CROSS.FCStd`：共享矩形双向槽斗，原生草图、放样、融合与切除；两个方向相同收分。
- `models/<原编号>/<原编号>.FCStd`：原生Tracking规格链接、独立Params尺寸和原有证据。编号仍可用于案例和BOM追溯，不表示独立几何模板。
- `data/shared-templates.json`：14个规格到两个共享形制的映射；其中12个为建筑规格，2个为通用默认规格。

历史证据与几何复用是两个维度。分类变为标准构件不会把C/D级尺寸提升为实测，也不会补足实际榫卯、耍头雕形或完整里转。

## 参数与单位

建筑规格继续使用物理毫米Params和独立OutputScale；通用默认规格保留原材分Params与MmPerFen。共享几何族的Configuration输入统一为物理毫米，OutputScale独立控制输出大小。通用默认规格使用固定2mm/材分的数值适配，再以MmPerFen/2控制输出；这仅延续旧展示单位，不引入新的历史材等判断。

| 形制 | 输入参数 | 单位 | 默认值 |
| --- | --- | --- | --- |
| STD-TIMBER | LengthMm / ThicknessMm / HeightMm | mm | 180 / 20 / 42 |
| STD-DOU-CROSS | LengthMm / WidthMm / HeightMm | mm | 64 / 64 / 40 |
| STD-DOU-CROSS | BottomInsetMm / ShoulderHeightMm | mm | 8 / 16 |
| STD-DOU-CROSS | SlotWidthMm / SlotDepthMm | mm | 20 / 16 |
| 两族 | OutputScale | 倍 | 1 |

规格参数仍在各规格文件的Params编辑，然后重计算；初次建立Tracking缓存时脚本完成重计算收敛。四个建筑斗规格的BottomWidth由Width-Length+BottomLength约束，因此不可独立修改两个方向收分。需要不同收分的三件斗不在本轮合并范围内。

| 建筑规格 | 共享形制 | 参数值依据 |
| --- | --- | --- |
| ZG-FANG / ZG-TI | STD-TIMBER | data/historic-components.json对应参数与原构件卡 |
| DL-FANG / DL-TI | STD-TIMBER | 同上，独乐寺独立证据 |
| BG-FANG / BG-TI | STD-TIMBER | 同上，保国寺独立证据 |
| FG-FANG / FG-TI | STD-TIMBER | 同上，佛光寺独立证据 |
| ZG-ROOT / ZG-SMALL | STD-DOU-CROSS | 同上，镇国寺独立证据 |
| FG-ROOT / FG-SMALL | STD-DOU-CROSS | 同上，佛光寺独立证据 |

有效范围只承诺已检查的上述规格、通用默认规格的1/2mm每材分、建筑规格的1:20/1:10，以及报告中的尺寸扰动点。任意新尺寸组合都须检查：正尺寸、槽口、剩余实体、装配与打印配合。不能把“可输入任意数值”当作“任意数值都合格”。

## 原生实现及维护

几何由FreeCAD创建。Tracking链接的内部CopyOnChangeGroup为原生规格缓存，外部源仍指向上述两个形制，不以手工复制固定几何管理规格。共享源的Params通过href读取最终原生特征上的Configuration输入，避免对象级循环依赖；这些输入不从几何结果反馈。修改几何族后必须重新生成并保存受影响规格，再运行全部受影响检查；不能只修改模板文件就认为已保存的规格缓存会自动更新。

依据：[FreeCAD原生链接及Tracking说明](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Std_LinkMake.md)、[FreeCAD表达式与隐藏引用](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Expressions.md)。实际行为以项目FreeCAD1.1.4独立重开、参数及迁移检查为准。

在FreeCAD Python中可调用`scripts/shared_templates.py`的`build_families()`重建两族，调用`rebuild_variant(id)`重建一个规格。原有build_models/build_complex/build_historic生成入口对这些规格转交给同一方法，不再另建几何树。

## 依赖与版本迁移

单个规格FCStd不再是自包含交付，必须连同共享模板。网页为共享规格提供依赖ZIP；装配、生产包均递归收集真实外链，包括Tracking源。

此次迁移会改变源文件字节和面编号，因此不能继续声称原646份文件字节不变。保留迁移前SHA256锁，提交几何等价报告，更新当前锁并重新登记生产接口；生产默认值仍为0，原数字研究形状必须保持。历史版本可从Git追溯，不覆盖为有打印间隙的几何。

迁移对比基线为Git提交278953f。一次性迁移验收脚本使用迁移前tmp/shared-merge-before快照；在新检出目录中，须先从该基线生成快照，不能用迁移后的规格充当迁移前对照。常规规格重建由rebuild_variant执行，独立再生验证记录见reports/shared-templates-regeneration-validation.json。
