> 本文为v0.1历史交付记录。其铺作内部和接口检查范围不足，已由后续整改核查指出；当前结果见ZG-DL-remediation-delivery.md，不应沿用本文旧检查结论认证构造。

# 两案整殿研究复原交付记录

本次实施位于 `/Users/charles/.codex/worktrees/zhenguo-dule-buildings/营造`，分支 `codex/zhenguo-dule-buildings`，基线 a128b60。保持独立，不合并 main、不推送，不改变主工作区的文件、索引或服务。主工作区已继续产生提交和未提交修改，不能用本分支文件覆盖回去。

## 交付

- ZG-RECORD、ZG-ZUCAI：镇国寺万佛殿，歇山、无内柱，每版416个模型实例。
- DL-RECORD、DL-DACHI：独乐寺山门，庑殿、分心槽，每版329个模型实例。
- FCStd 原生参数装配、逐件属性证据、STEP/STL研究导出、完整自含 FreeCAD ZIP、网页分层/剖切/差分与下载。
- 砖瓦围护示意。RECORD表示采用论文转引的记录，不表示本项目测量或已取得全套测绘原书。全书、屋角详图和隐蔽接头仍需补证。推断与文献明确缺口分别保留。

## 检查与边界

四版保存重开、目录迁移、实际ZIP解压重开、实体有效闭合、全约束草图、原生装配与内部链接、默认/1:100缩尺、跨度/举高扰动、原生分层展开、STEP实体数与体积以及网格包围盒检查均通过。检查记录关联源模型SHA256。

主体构件的接触/交叠候选均连通到柱；不等于承压足迹、结构安全或传统榫卯验证。铺作内部、椽列、门窗及围护不作承压认证。镇国寺每版136对、独乐寺每版120对主体未加工交叠保留在报告中。不是直接装配打印生产包。

网页26项回归通过。人工浏览检查了建筑和版本切换、同步比较、分类高亮、分层、剖切、展开、拾取后逐属性依据、原佛光寺兼容与390像素宽布局。修复了比较状态下建筑切换的旧网格匹配问题；旧版不支持的属性差分选项禁用。292项锁定资产未变；旧生成资产仅公共建筑说明与目录中的建筑栏目有授权更新，其他模型、佛光寺导出与生产包保持基线内容。

## 复现与预览

在本 worktree 使用 FreeCAD 自带 Python：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_zg_building.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/validate_building_studies.py ZG
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_dl_building.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/validate_building_studies.py DL
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/export_web.py --buildings-only ZG DL
npm --prefix web run check
node scripts/audit_building_study_isolation.mjs
PORT=4191 node web/server.mjs
```

访问 `http://localhost:4191/buildings.html?building=BLD-ZG`，或 `?building=BLD-DL`。服务仅绑定127.0.0.1。构件数量和屋面轮廓拓扑变更需重新建模，不能仅改输出缩尺。源包可独立打开FCStd；重建脚本需项目环境及FreeCAD，不是软件运行环境安装包。

## 后续整合注意

当前不执行整合。主线与本分支都修改了 `web/buildings.js`、`web/generated/catalog.json`，且主线正在继续工作；以 `reports/buildings/ZG-DL-delivery.json` 的只读快照为准，真正整合时需重新比较。

后续若获准整合，应人工保留主线网页修正，再接入建筑注册表和新证据面板；目录仅增补 buildings 字段，不覆盖 printing/parts/assemblies。`scripts/export_web.py` 与 `scripts/export_buildings.py` 的全量/定向导出入口需结合届时主线检查。新模型重建使用的通用原语 helper 在主线上也已更新，应先审查差异再重建两案、验证及定向生成新包，不能直接沿用旧检查报告。不得触碰其他会话未提交改动，不以 reset、全量文件复制或自动冲突选择方式整合。
