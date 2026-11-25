# ASM-005 7铺作重栱·双抄双下昂

版本0.1.0，补间重栱计心数字研究装配。90实例：74件对应栱枓清单，另有16段方材展示。尚未打印验证。

[FreeCAD总装](ASM-005.FCStd) · [分层](ASM-005-exploded.FCStd) · [STEP](ASM-005.step) · [BOM](bom.json) · [原生加工记录](machining.json)

[资料、数量和解释](../../docs/assemblies/complex-dougong.md) · [独立验证](../../reports/ASM-005-independent-validation.json)

在FreeCAD打开总装，Assembly下是加工后实例；Machining组保留每件原生毛坯外链和Part::Cut加工树。原件模板仍在../../models。必须保留全部目录依赖。

Layout.MmPerFen控制缩尺（默认2，另验1），ExplodeFen控制分层（默认0、分层12）。加工始终在总装坐标中计算，分层只移动最终结果，不会让加工孔口消失。改变模板尺寸需重新检查整个装配。

每实例加工后STL在parts/，单位毫米，保留总装坐标；切片时需各件移至打印平台。这些是研究导出，没有打印公差与实物配合验证。独立模型下载是未加工模板，不能代替装配内加工后的形状。

数量对照匹配不等于传统空间位置、榫卯和受力已核定；长昂身的投影解释、斜率、原生适配切口、左右方材截段的限制见研究文档。未含柱身、屋架、压昂尾和连续枋中央交口。

![总装](../../previews/ASM-005/assembled.png)
![分层](../../previews/ASM-005/exploded.png)

复现：FreeCAD内置Python运行scripts/build_complex.py --only ASM-005，再运行scripts/validate_complex.py --only ASM-005。模板先运行scripts/build_complex.py --parts；网页最后运行scripts/export_web.py。
