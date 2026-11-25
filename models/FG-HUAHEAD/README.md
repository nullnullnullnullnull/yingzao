<!-- BEGIN GENERATED COMPONENT CARD -->
# FG-HUAHEAD 佛光寺东大殿·承昂华头子前段研究件

资产类别：标准构件；对象角色：component_research；版本：0.3.0。

状态：实物案例研究件 / 待核实。所有几何及装配来自FreeCAD，未实物打印验证。

几何范围：共享研究形制的建筑尺寸规格；原证据等级保留，未加工。
证据范围：证据及假设独立保留；共享几何不构成历史形制定稿。
默认生产资格：component_trial；生产补偿按装配实例，不在原参数中添加。

## 共享形制与独立规格

形制：STD-HUAHEAD-FRONT；规格身份：建筑尺寸规格；参考规格：ZG-HUAHEAD。
[共享源](../../models/templates/STD-HUAHEAD-FRONT/STD-HUAHEAD-FRONT.FCStd)。使用FreeCAD原生Tracking链接，Params保留独立规格；交付须包含共享源依赖。
几何族、建筑尺寸与输出缩尺分别管理。修改共享源后重建规格、复检受影响装配和生产接口，禁止沿用旧面编号。

平顶TipHeight随Height；非对称前段Length由Rear+Front驱动，Rear保留有符号坐标含义。

## 参数、依据与适用范围

历史尺寸单位毫米；默认1:20，另验1:10。

| 参数 | 默认值 | 单位 | 含义 / 依据 |
| --- | --- | --- | --- |
| Length | 798.0 | mm | D · 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。 |
| Thickness | 210 | mm | B · SRC-014 PDF26 · 手工样本统计后采用210；去特异均值210.3 |
| Height | 315 | mm | B · SRC-014 PDF27 · 讲稿15分×21；未冒充每件现状实测 |
| TipHeight | 315 | mm | D · 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。 |
| Roll | 191.1 | mm | D · 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。 |
| Drop | 110.25 | mm | D · 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。 |
| Rear | -861.0 | mm | D · 本轮假设 · 105分展示尾段；未取得原件全长 |
| Front | 1659.0 | mm | D · 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。 |
| OutputScale | 0.05 | 倍 | 独立输出缩尺1:20；另验证1:10，不改变历史尺寸 |

在FreeCAD Params修改并重计算；仅承诺已记录规格与检查点，不认证任意参数组合。几何调整需重新导出并核对装配。

依据：SRC-014；定位：讲稿PDF17、26–28；SRC-012 PDF14附表1。

- [肖旻《镇国寺大殿尺度规律研究》](https://www.jgcm.ac.cn/jah/cn/article/pdf/preview/10.12329/20969368.2024.02006.pdf)
- [张荣《中国五台山佛光寺东大殿建筑数字化勘察数据分析与唐代材分°营造法式研究》](https://www.kaah.or.kr/download/mailing/kaah_seminar_presentation1_1.pdf)

## 假设与待核项

- 依据公开研究资料建立的类型研究复原；具体轴位尚未落实，不能称该建筑某轴位实物的逐件精确复制。
- 尺寸证据A实测转引、B文献复原、C图线推导、D本轮假设；源件参数卡逐项保留。
- 卷杀折线、欹凹、端部坐斗和隐蔽交口为研究简化；原生布尔适配不代表传统榫卯定稿。
- 未包括完整屋架、连续枋交口、柱身及制造公差；未经打印、木工锁定或承载验证。
- 两端下皮卷杀用折线研究近似；本轮未取得完整榫卯详图。

## 源件与研究输出

[FreeCAD](FG-HUAHEAD.FCStd) · [STEP](../../exports/FG-HUAHEAD/FG-HUAHEAD.step) · [STL](../../exports/FG-HUAHEAD/FG-HUAHEAD.stl) · [预览](../../previews/FG-HUAHEAD/views.png)
源件为研究模板；实际交口与逐件生产输出属于相应装配，不以模板STL代替加工件。
分类以当前data登记为准；保留的旧CAD元数据为历史快照，重新建模时写入当前分类。

[案例证据](../../docs/cases/FG.md) · [角色与候选边界](../../docs/envelopes-and-proxies.md)
<!-- END GENERATED COMPONENT CARD -->

## 项目补记（手工维护）

此区在日常生成时保留；请在生成标记以外添加说明。

<details>
<summary>历史迁移补记（保留原文，当前分类及形制以上方登记为准）</summary>

## 第二轮共享参数形制

版本0.3.0，标准构件的独立建筑规格（DOU-004为通用默认规格）。共享源：STD-HUAHEAD-FRONT。使用FreeCAD原生Tracking链接；Params编辑尺寸，OutputScale独立控制输出。原参数值、来源和研究假设不变；此分类不代表历史形制已核验。源件必须连同models/templates依赖交付。

中央加高、平顶、非对称前段是独立形制。平顶的TipHeight随Height，非对称前段Length由Rear+Front驱动；Rear保留原有有符号坐标含义。

</details>
