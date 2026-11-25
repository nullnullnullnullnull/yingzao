# 初始化、迁移与日常重建

当前权威数据是 `data/` 中已经完成迁移的登记；旧Python脚本中的初始常量不是最新模型数据库。此流程修复问题台账03，不改变历史参数、几何或生产间隙。

## 入口与写入范围

| 入口 | 用途 | 允许写入 | 防覆盖约束 |
| --- | --- | --- | --- |
| `prepare_historic.py --output-root 新目录` | 隔离重现最初四案例草案 | 全新隔离目录的10份JSON及说明 | 不指定目标即拒绝；目标不得存在，也不能指向维护项目目录或符号链接；项目内只允许tmp下新目录 |
| `component_cards.py` | 日常元数据卡同步 | 53件历史卡及2个共享默认规格卡 | 批次先校验全部元数据；只更新生成标记内内容，保留外部手工补记；不写JSON或CAD |
| `component_cards.py --migrate-legacy` | 一次性把旧卡转换为受管理卡 | 同上 | 保留旧补记章节，明确标为历史；旧原文完整版本可由Git回查 |
| `build_historic.py --parts --only 构件ID…` | 依据当前JSON重建指定源件 | 所选模型、交换格式、预览、卡及检查记录 | 共享件委派统一Tracking工厂；共享或角色元数据缺失则在写入前拒绝，不能降级成旧专用几何 |
| `shared_templates.rebuild_variant(id)` | 日常重建一个共享规格 | 所选规格及卡、导出 | 必须匹配登记家族；缺少共享源时拒绝，不暗中重新初始化整个模板库 |
| `build_historic.py --only 装配ID…` | 已确认模型修订后的研究装配重建 | 对应装配和导出 | 重建前校验当前历史登记；不回写分类或历史参数 |
| `merge_shared_templates.py --migrate` / `shared_round_two.py --migrate …` | 历史一次性迁移记录 | 当前项目拒绝重复执行 | 登记版本已到达或超过目标版本、或规格已共享时，第一步即停止 |

初始化草案不包含后续共享、角色及D2修订，也不创建任何CAD。输出带有醒目的历史草案说明；不能把该目录的JSON复制回当前项目。没有 `--force` 覆盖选项。

## 卡片与模型元数据

当前卡的分类、角色、共享源、版本、参数、形状控制、证据和全部假设来自现行JSON；同一渲染函数用于卡片同步、历史源件和共享规格重建。不存在先写“专用件”再追加“共享标准件”的当前状态拼接。旧迁移补记保留在历史说明区，其文字不代表当前状态。

卡片的 `BEGIN GENERATED COMPONENT CARD` / `END GENERATED COMPONENT CARD` 标记界定生成区；在外部添加项目注记，日常重建逐字保留。缺失/重复标记会报错；未转换旧卡不会被日常模型重建静默覆盖，须先完成显式卡片转换。

现有CAD保留原字节基线。实际重建出的新CAD使用现行分类、角色、证据范围与生产资格；共享源继续通过原生Tracking绑定。旧CAD元数据是历史快照，不能据其旧分类覆盖现行登记。

## 日常使用

只同步说明，使用系统Python即可：

```sh
python3 scripts/component_cards.py
```

需要按已确认模型修改重建CAD时，使用FreeCAD Python：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_historic.py --parts --only BG-ROOT BG-SUPPORT
```

这是模型修订命令，会改写所选CAD，不能作为纯文档更新步骤。共享几何源及规格更新后，先做几何差分和受影响装配检查，再按生产方案归档旧锁、建立新锁并重新登记面与验证生产导出，最后同步网页；不能直接改哈希掩盖几何变化。本轮仅同步卡片，CAD重建只发生在临时隔离副本中。

隔离重现旧草案的示例（目标必须尚不存在）：

```sh
python3 scripts/prepare_historic.py --output-root tmp/legacy-four-cases-draft
```

## 检查

`python3 scripts/test_workflow_metadata.py` 检查默认拒写、维护目录保护、目标存在/符号链接拒绝、隔离初始化、角色/共享元数据缺失拒绝、重复迁移拒绝、卡片手工补记与幂等性。

FreeCAD Python运行 `scripts/validate_rebuild_workflow.py`，在隔离副本实际重建17件：9个共享规格覆盖7族，另含4个耍头包络与4个关系辅助块。校验新CAD的角色、分类、Tracking依赖、几何等价及证据保留；重复执行两个实际重建入口确认手工注记保留；模拟元数据损坏与四个旧迁移入口，确认无部分写入。结果见 `reports/rebuild-workflow-validation.json`。

隔离回归同时修复了STD-TIMBER的再生参数适配：建筑规格使用Length/Thickness/Height的实物毫米，通用原型使用LengthFen等材分字段，二者分别绑定。重建后必须通过两个尺度的外包尺寸2倍、体积8倍检查，避免把仍停留在原型尺寸的有效实体误判为重建成功。
