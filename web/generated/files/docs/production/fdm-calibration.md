# FDM暂定工艺与实物校准

用户指定：FDM，0.4mm喷嘴，0.2mm层高。打印机、材料、实际挤出线宽、成形空间、方向、温度和流量尚不确定。配置见data/production/process.json；全部calibrated/printed仍为false，未选择最终配合间隙。

1. 确定设备与材料后记录完整切片配置、耗材、实际线宽、有效成形空间和方向。先校准设备尺寸与流量，再评估局部配合；不要同时叠加未记录的孔补偿、全局缩放和本项目间隙。
2. 使用production/calibration已有16对试样（4种接口×4档总间隙），保持同一方向和工艺；data/production/measurements.csv预留每对3次重复，共48行，测量及手感栏空白表示未测。编号对应index.json。
3. 测量啮合区公母尺寸，记录插入和保持情况、是否后加工；卡尺测量方向和位置保持一致。不把试样外包络宽度当作榫卯啮合宽度。
4. 按设备、材料、方向分组选择间隙；0.2mm只是试样档位。再打印含承压面与止挡的代表节点，确认插入、间隙、支承及保形。试样成功不自动认证整组顺序与锁定。
5. 检查本轮薄壁风险后切片，逐层检查尖端、小榫、悬空与支撑接触。整组承载需独立定义工况并实测，当前展示件不提供承载认证。

0.4mm喷嘴不等于0.4mm实际线宽。筛查中的0.8/1.2mm是本项目二/三倍喷嘴直径的预警线，不能替代切片线宽、壁数与强度检查。0.2mm层高属于用户暂定设置，并非已完成工艺优化。

公开工艺依据：[Prusa建模建议](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)、[层与周边](https://help.prusa3d.com/article/layers-and-perimeters_1748)、[挤出倍率校准](https://help.prusa3d.com/article/extrusion-multiplier-calibration_2257)。这些说明用于确定检查项目，不构成对未知打印机或材料的适用性保证。

339个gap020倍率1生产件的原生包络已另查，最长轴向包络为ASM-005/Ang1约586mm（原装配坐标下，尚未优化打印方向）。设备型号未定，不能确认整件可放入；见reports/print-envelope-screening.json。需按实际成形空间核对摆放与缩尺，必要时另做可追溯的分段连接生产方案，不能静默截断研究长昂。
