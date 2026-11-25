<!-- BEGIN GENERATED COMPONENT CARD -->
# CHEN-101 足材衬方头·90

资产类别：标准构件；对象角色：component_research；版本：0.2.0。

状态：装配研究构件。所有几何及装配来自FreeCAD，未实物打印验证。

几何范围：ASM-003至005；源件为未加工模板，装配内保留原生切口。
证据范围：证据及假设独立保留；共享几何不构成历史形制定稿。
默认生产资格：component_trial；生产补偿按装配实例，不在原参数中添加。

## 共享形制与独立规格

形制：STD-TIMBER；规格身份：通用默认规格；参考规格：CHEN-101。
[共享源](../../models/templates/STD-TIMBER/STD-TIMBER.FCStd)。使用FreeCAD原生Tracking链接，Params保留独立规格；交付须包含共享源依赖。
几何族、建筑尺寸与输出缩尺分别管理。修改共享源后重建规格、复检受影响装配和生产接口，禁止沿用旧面编号。

## 参数、依据与适用范围

1、2 mm/材分为展示缩尺；默认2。模板不含装配现场切口。

| 参数 | 默认值 | 单位 | 含义 / 依据 |
| --- | --- | --- | --- |
| MmPerFen | 2 | mm/材分 | 输出缩尺，验证1和2，不是历史材等 |
| LengthFen | 90 | 材分 | 卷十七五/六铺作 |
| ThicknessFen | 10 | 材分 | 材厚 |
| HeightFen | 21 | 材分 | 条文足材 |

在FreeCAD Params修改并重计算；仅承诺已记录规格与检查点，不认证任意参数组合。几何调整需重新导出并核对装配。

依据：EV-018 / EV-019；定位：SRC-011 PDF45–46 / 四十二、四十三；卷四、卷十七。

- [卷三十下昂侧样·PDF45–46](https://upload.wikimedia.org/wikipedia/commons/b/bb/SSID-10513839_%E8%90%AC%E6%9C%89%E6%96%87%E5%BA%AB%E7%AC%AC%E4%B8%80%E9%9B%86%E4%B8%80%E5%8D%83%E7%A8%AE%E7%87%9F%E9%80%A0%E6%B3%95%E5%BC%8F_6.pdf)
- [卷十七外檐补间重栱计心清单](https://zh.wikisource.org/wiki/營造法式_(四庫全書本)/卷17)
- [卷四栱、飞昂、耍头与枓](https://zh.wikisource.org/wiki/營造法式_(四庫全書本)/卷04)

## 轴向

X为主长向，Y居中厚度，Z向上；昂以头上坐枓中心为X=0。

## 假设与待核项

- 尺寸与用途限本轮研究；细部与坐枓处沿用研究草模解释。
- 装配中的交口由明确的构件接触扣除生成，保留FreeCAD原生布尔特征；不是已逐项核定的传统榫卯。

## 源件与研究输出

[FreeCAD](CHEN-101.FCStd) · [STEP](../../exports/CHEN-101/CHEN-101.step) · [STL](../../exports/CHEN-101/CHEN-101.stl) · [预览](../../previews/CHEN-101/views.png)
源件为研究模板；实际交口与逐件生产输出属于相应装配，不以模板STL代替加工件。
分类以当前data登记为准；保留的旧CAD元数据为历史快照，重新建模时写入当前分类。
<!-- END GENERATED COMPONENT CARD -->

## 项目补记（手工维护）

此区在日常生成时保留；请在生成标记以外添加说明。

<details>
<summary>历史迁移补记（保留原文，当前分类及形制以上方登记为准）</summary>

## 共享形制与独立尺寸

几何版本0.2.0。共享模板：STD-TIMBER；模板源文件位于models/templates/STD-TIMBER/STD-TIMBER.FCStd。原生FreeCAD Tracking链接保留独立Params规格，修改一个建筑的尺寸不会修改其他规格。不是按整体缩放管理尺寸。

源文件必须连同共享模板下载；网页提供完整FreeCAD依赖包。历史尺寸、出处与证据分级仍属于本规格；共享几何不代表实物形制已核验。修改几何后须重新核对装配切口与生产补偿。

</details>
