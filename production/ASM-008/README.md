# ASM-008 参数化生产试样

研究原模型保持不变。默认生产仅包含资格允许的构件，排除关系辅助块和未确认耍头包络；排除明细见manifest.json。此子集不代表完整斗拱，原研究场景及候选仅供研究。打开ASM-008-production.FCStd默认总间隙0，ASM-008-gap020.FCStd保存为总间隙0.2mm试样。修改PrintProfile.FitClearanceMm后重计算；重新导出STL才能反映更改。预导出gap020/parts只对应0.2mm、OutputScaleFactor=1。

总间隙定义：相对双侧每侧一半；单侧接触面取全值。先按OutputScaleFactor缩尺，再按最终毫米进行局部切除；不按整件比例缩小。当前67个已登记侧面区域，30个实例，未支持与保护面见interfaces.json。

PrintProfile.BlindDepthAllowanceMm是显式盲孔接口的独立深度余量；本装配没有已登记盲孔，非零不会套用到未知节点。盲孔参数示例见独立试样。原生侧面切除保留支承标高，不保证支承面积完全不变。

本模型尚未设备/材料校准；没有全局收缩、象脚或切片补偿，不代表整组已能装配。接口插入检查为单对离散路径检查，不是完整装配顺序证明。

完整依赖包必须保留production、assemblies、models目录。源件版本变化后应重新登记面与检查，不应沿用旧面序号。
