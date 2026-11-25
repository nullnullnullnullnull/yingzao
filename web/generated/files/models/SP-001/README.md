# SP-001 斗口跳单头华栱

类别：不可复用的专用模型。状态：研究专用件，未打印验证。

[FreeCAD 源文件](SP-001.FCStd) · [视图](../../previews/SP-001/views.png)

用途与出处见 [斗口跳选型](../../docs/assemblies/doukou-tiao-research.md)。仅为 ASM-001 当前研究变体，不替代通用标准件。

## 参数

| 参数 | 默认值 | 单位 |
| --- | --- | --- |
| `CentreSeatFen` | 10.0 | 材分 |
| `EndSeatFen` | 10.0 | 材分 |
| `EyeDepthFen` | 9.0 | 材分 |
| `HeightFen` | 21.0 | 材分 |
| `InnerReachFen` | 16.0 | 材分 |
| `LengthFen` | 72.0 | 材分 |
| `MmPerFen` | 2.0 | mm/材分 |
| `NotchDepthFen` | 5.0 | 材分 |
| `NotchWidthFen` | 20.0 | 材分 |
| `RollCount` | 4 | 瓣（拓扑只读） |
| `RollDropFen` | 9.0 | 材分 |
| `RollStepFen` | 4.0 | 材分 |
| `SideReliefDepthFen` | 1.0 | 材分 |
| `SideReliefWidthFen` | 10.0 | 材分 |
| `ThicknessFen` | 10.0 | 材分 |

参数在 FreeCAD 的 Params 属性中修改，重计算后检查。仅验证默认形制及1、2 mm/材分展示尺度，不表示历史材等。
SP-001 的 LengthFen 为72材分双头原型长度；截取后的实际长为 LengthFen/2+InnerReachFen，即默认52材分。

## 假设与限制

- 继承 GONG-001 的暂拟卷杀与坐枓处规则
- 内端截到 X=-16 材分为展示假设，外端保留原型 X=36
- 足材高度21与补入的子荫用于本研究节点，不宣称已核完整历史形制

- 本件及对应装配尚未打印，未加入制造公差。
