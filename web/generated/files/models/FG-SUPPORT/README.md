<!-- BEGIN GENERATED COMPONENT CARD -->
# FG-SUPPORT 佛光寺东大殿·昂尾承压展示块

资产类别：研究辅助对象；对象角色：relationship_proxy；版本：0.1.0。

状态：D级关系辅助对象。所有几何及装配来自FreeCAD，未实物打印验证。

几何范围：关系辅助几何；非历史构件，非真实梁架或打印夹具。
证据范围：D；仅昂尾关系展示，真实承压构件、压重和屋架连接未取得依据。
默认生产资格：excluded_proxy；生产补偿按装配实例，不在原参数中添加。

此件为关系辅助对象，不是真实梁架、历史标准构件或打印夹具；不进入默认生产。

## 参数、依据与适用范围

历史尺寸单位毫米；默认1:20，另验1:10。

| 参数 | 默认值 | 单位 | 含义 / 依据 |
| --- | --- | --- | --- |
| Length | 210 | mm | D · 本项目关系展示块参数；不代表实测构件或已还原耍头 |
| Thickness | 210 | mm | D · 本项目关系展示块参数；不代表实测构件或已还原耍头 |
| Height | 126 | mm | D · 本项目关系展示块参数；不代表实测构件或已还原耍头 |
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
- 连接与端部轮廓待详图；直方仅表示本轮支承包络，不冒充已复原的耍头雕形。

## 源件与研究输出

[FreeCAD](FG-SUPPORT.FCStd) · [STEP](../../exports/FG-SUPPORT/FG-SUPPORT.step) · [STL](../../exports/FG-SUPPORT/FG-SUPPORT.stl) · [预览](../../previews/FG-SUPPORT/views.png)
源件为研究模板；实际交口与逐件生产输出属于相应装配，不以模板STL代替加工件。
分类以当前data登记为准；保留的旧CAD元数据为历史快照，重新建模时写入当前分类。

[案例证据](../../docs/cases/FG.md) · [角色与候选边界](../../docs/envelopes-and-proxies.md)
<!-- END GENERATED COMPONENT CARD -->

## 项目补记（手工维护）

此区在日常生成时保留；请在生成标记以外添加说明。

<details>
<summary>历史迁移补记（保留原文，当前分类及形制以上方登记为准）</summary>

## 对象角色与本轮核查

角色：relationship_proxy；分类：研究辅助对象。

D；仅昂尾关系展示，真实承压构件、压重和屋架连接未取得依据。默认生产资格：excluded_proxy。源 CAD 与原始包络保持不变，分类以本卡和 data/historic-components.json 为准。

[逐案证据与候选说明](../../docs/envelopes-and-proxies.md)。

</details>
