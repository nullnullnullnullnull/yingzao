# FG-TALK

专用参数化研究装配；1175个模型实例，非已核历史构件总数。

全部几何使用FreeCAD原生特征，铺作模板内部链接，自包含；无外部CAD依赖。Params为实物毫米，OutputScale默认0.02（1:50）。屋面示意轮廓随脚本重建；其他原生表达式驱动的木构随参数重算。

形制、定位、截面和隐藏接头分别记录，不能用于未经复核的木工加工或承载设计。保留交叠，不作伪精确榫卯。STEP与STL仅为未加工研究几何，未加入打印配合。

来源及补足见docs/buildings/FG.md和data/buildings/FG.json；构件清单见members.json；数字检查见reports/buildings/。
