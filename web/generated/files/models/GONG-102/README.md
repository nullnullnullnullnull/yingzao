# GONG-102 第二抄长身华栱

FreeCAD参数模板，版本0.1.0。类别：标准构件。未打印验证。

[FCStd](GONG-102.FCStd) · [STEP](../../exports/GONG-102/GONG-102.step) · [STL](../../exports/GONG-102/GONG-102.stl) · [四视图](../../previews/GONG-102/views.png)

装配下载及逐件STL为加工后的实例；本页单件是未加工模板，不能混淆。

证据：EV-018 / EV-019；SRC-011 PDF45–46 / 四十二、四十三；卷四、卷十七。

| 参数 | 默认 | 单位 | 依据与含义 |
| --- | --- | --- | --- |
| `MmPerFen` / 展示尺度 | 2 | mm/材分 | 输出缩尺，验证1和2，不是历史材等 |
| `LengthFen` / 长 | 112 | 材分 | 第二抄四跳，七铺作第二跳减长的本轮解释 |
| `ThicknessFen` / 厚 | 10 | 材分 | 材厚 |
| `HeightFen` / 高 | 21 | 材分 | 足材研究选型 |
| `RollCount` / 卷瓣数 | 4 | 瓣 | 固定拓扑 |
| `RollStepFen` / 瓣长 | 4 | 材分 | 条文 |
| `RollDropFen` / 下杀 | 9 | 材分 | 条文 |
| `EndSeatFen` / 端坐处 | 10 | 材分 | 研究解释 |
| `CentreSeatFen` / 心坐处 | 10 | 材分 | 研究解释 |
| `EyeDepthFen` / 眼深 | 9 | 材分 | 足材解释 |
| `NotchWidthFen` / 底口宽 | 20 | 材分 | 卷四 |
| `NotchDepthFen` / 底口深 | 5 | 材分 | 卷四 |

在Params修改并重计算；原生草图完全约束。RollCount为拓扑只读。只验证默认形制、1/2 mm/材分及一个几何扰动点；不认证任意参数区间。身长120/240/150/270/170、昂栓80/95/115、暗栔46/76、衬方90/120分别用命名规格登记，保留同族参数及生成规则。

X为主长向，Y居中厚度，Z向上；昂以头上坐枓中心为X=0。

## 解释与省略

- 尺寸与用途限本轮研究；细部与坐枓处沿用研究草模解释。
- 装配中的交口由明确的构件接触扣除生成，保留FreeCAD原生布尔特征；不是已逐项核定的传统榫卯。

[研究、数量与加工边界](../../docs/assemblies/complex-dougong.md)；[模板检查](../../reports/complex-templates-validation.json)。
