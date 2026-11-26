# 营造 · 构件与斗拱图录

本地静态网页，浏览项目现有的全部95个模型与尺寸规格和9个研究装配（含1个局部节点）。无需安装 npm 依赖，Three.js 已以固定版本保存在 `vendor/`，附 MIT 许可证；运行时不请求外部 CDN。

## 启动

在项目根目录运行：

```sh
npm --prefix web run dev
```

打开 [本地图录](http://localhost:4173)。服务仅监听本机 `127.0.0.1`；在终端按 Ctrl+C 停止。若端口被占用，可用 `PORT=4174 npm --prefix web run dev` 更换端口。

已提交的 `generated/` 可直接浏览，日常启动不需要 FreeCAD。不能以双击 `index.html` 的 `file://` 方式运行，因为浏览器需要通过 HTTP 读取模块与网格文件。

## 使用

- **构件库**：按枓类、栱类、昂类、附属构件、专用件和比例样块筛选，也可按标准 / 专用资产及形制体系组合筛选；搜索兼容“斗/枓、拱/栱”。
- **3D 检视**：拖动旋转、滚轮或触控缩放；支持视角复位、正面、侧面和俯视，并可切换既有三视图。浏览器无法显示3D时提供视图回退。
- **构件详情**：查看只读参数、实际外包尺寸、文献定位和待考证内容；下载 `.FCStd`、STEP与STL。
- **斗拱设计**：查看斗口跳的10个实例，以及上昂—靴楔局部节点的5个实例；分层展开、隐藏零件、选中高亮并跳转到对应构件。
- **装配下载**：FreeCAD ZIP包包含各自的总装、分层文件及全部源件（ASM-001为7种，ASM-002为5种），解压后保留目录结构即可打开；另提供整体STEP和BOM。
- **项目资料**：查看出处、核验说明和原文扫描页。构件与设计可通过地址栏中的哈希链接直接定位。

本页只展示 FreeCAD 已保存的几何，不在浏览器中创建或修改 CAD 模型。尺寸参数与装配修改仍在 FreeCAD 中完成。

## 更新模型后同步网页

先按既有流程更新模型、配置、导出文件和预览，再在项目根目录运行：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/export_web.py
npm --prefix web run check
```

导出脚本从 `data/components.json`、`data/advanced-components.json`、`data/advanced-sources.json`、`data/complex-components.json`、`data/assemblies/*.json`、保存的 `.FCStd` 及构件说明中读取数据，更新：

- `generated/catalog.json`：构件、参数、出处、分类与装配清单。
- `generated/meshes/`：FreeCAD 曲面离散后的浏览器只读网格；装配实例采用 FreeCAD 中的真实位置。
- `generated/thumbs/`：从同一 FreeCAD 几何生成的图录缩略图。
- `generated/files/`：源文件、展示导出、资料与装配依赖包的下载副本。

分层位移也从 FreeCAD 的分层状态读取。浏览器仅对这组展示位移作插值；不会重新计算榫卯或装配位置。`models/` 和 `assemblies/` 中的原件仍是权威源文件，下载副本不可作为新的维护入口。

导出脚本使用与项目模型脚本相同的 FreeCAD 环境路径约定，支持 `YINGZAO_FREECAD_LIB`。网页代码为原生 HTML/CSS/ES Module，`server.mjs` 仅负责本地静态文件服务；也可将整个 `web/` 目录放在静态服务器运行。

## GitHub Pages 部署

公开仓库为 [nullnullnullnullnull/yingzao](https://github.com/nullnullnullnullnull/yingzao)，网站地址为 [在线图录](https://nullnullnullnullnull.github.io/yingzao/)，整体建筑专题为 [buildings.html](https://nullnullnullnullnull.github.io/yingzao/buildings.html)。

仓库 Settings → Pages → Build and deployment 的 Source 选择 **GitHub Actions**。工作流位于 `.github/workflows/pages.yml`：推送 `main` 或手动运行时先执行 `npm --prefix web run check`，通过后上传静态文件并部署；拉取请求只执行检查。所有模型网格、缩略图、资料与下载包都来自已提交的 `web/generated/`，CI 不重新建模，不需要 FreeCAD 或 npm 依赖安装。

部署目录以 `web/` 为基础，移除本地服务器、测试、npm 配置与开发说明，加入项目 MIT 许可证和第三方内容说明，保留 Three.js 自带许可证。页面资源采用相对路径，兼容 `/yingzao/` 仓库子路径；构件详情使用哈希路由，无需服务器重写。新增网页资源时继续使用相对路径。

模型变更后，先运行 FreeCAD 导出脚本及网页检查，再将权威源文件和对应 `web/generated/` 一同提交、推送。部署失败可从 Actions 查看检查或 Pages 错误；修复后重新运行工作流。此流程不修改源模型的研究、加工或打印验证状态。

## 验证

`npm --prefix web run check` 执行 JavaScript 语法和9项数据测试：资产清单同步、网格有效性及尺寸、下载路径、源文件校验值、组合搜索、装配关系和直达路由（部分检查合并在同一测试中）。

此外完成了本机浏览器检查：真实WebGL渲染、旋转、搜索与空结果、文献详情、分层滑块、实例隐藏和高亮、关联构件跳转、下载入口、项目资料、390px窄屏及无横向溢出。浏览器测试只验证网页表现，不改变原模型的研究或打印验证状态。

第二批更新另核对了昂类筛选、奉国寺体系筛选、琴面昂和专用轮廓的真实3D显示、原论文出处链接、毫米参数与独立缩尺、390px窄屏及既有斗拱页面切换；无新增浏览器错误。数字模型独立检查见 `reports/advanced-independent-validation.json`，网页检查见 `reports/advanced-web-validation.json`。

上昂节点新增检查：来源和BOM层名从设计配置读取，STEP实体数随实例数显示，专用件颜色由资产类别决定。ASM-002实际网页ZIP已经解压到临时目录，在FreeCAD独立重开并核对5种依赖与接触；命令为 `scripts/validate_upper_node.py --bundle web/generated/files/ASM-002-FreeCAD.zip`。网页详情见 `reports/ASM-002-web-validation.json`。

复杂铺作新增ASM-003/004/005（54/68/90实例），支持逐层、隐藏和关联；设计卡并排比较。单件库的新增模型明确为未加工模板，设计下载中的“加工后逐件STL”才对应实际装配切口。源件包保留全部CAD依赖，装配中保留原生加工树。三组实际ZIP均已在独立目录重开验证。


## 四处实物古建研究案例

ASM-006镇国寺33实例、ASM-007独乐寺山门23实例、ASM-008保国寺33实例、ASM-009佛光寺33实例，共122实例。新增53个专用模板，均为实物毫米参数和独立缩尺。网页在主面板提示轴位及隐藏榫卯待核，在“依据”展示A/B/C/D逐项尺寸表，明确建模BOM不是已核历史清单。

所有案例支持分层、隐藏、高亮、关联、源件与加工后STL下载。FreeCAD包附逐案参数、资料出处及边界说明，需保留目录结构。日常重建读取当前data登记：先完成元数据检查，按已确认修改选择性运行build_historic.py --parts与装配检查，再更新受影响生产接口并同步网页。prepare_historic.py只用于全新隔离目录的历史草案重现，不能作为日常再生第一步。卡片可独立运行component_cards.py同步；完整入口及写入边界见[重建流程](../docs/rebuild-workflow.md)。

## 打印生产版本

详情“打印生产”页显示装配的补偿覆盖、保护面、待处理区域、试样配置及下载，可切换研究原件、0.2毫米试样和已导出的自定义配置。单件页列出生产实例所属装配；无配合上下文的模板不自动缩小。网页不编辑几何，修改FreeCAD的PrintProfile参数并重新导出后，用FreeCAD Python运行scripts/export_web.py更新。下载的生产FreeCAD包包含原始来源依赖，解压时保留目录结构。工艺含义及限制见[生产说明](../docs/production/README.md)。

## 整体建筑复原专题

导航“整体建筑”进入 `buildings.html`，首例佛光寺东大殿。FG-2007采用2007论文首页明确的尺度解释，FG-TALK采用张荣完整公开讲稿；2021年ISPRS研究关联方法，未虚构独立尺寸版。每版1175个建模实例、36柱与8类铺作模板，数量不是已核历史清单。

专题支持并排版本比较与同步视角、8层显隐、FreeCAD原生分层位移、南半部视图剖切、D级推断形状高亮、版本坐标/体积差异高亮、点击逐件证据与下载。默认展示主要木构，椽列、平闇门窗和围护可单独打开。比较依据与缺口始终可读；3D不可用时回退为FreeCAD导出投影。

两版均含推断和简化。未加工交叠见每版报告，原226对报告仅检查主体木构；编号15已扩展至全部跨实例，分别检出3327/3333对，按围护/椽/铺作/平闇/主体分流；铺作复合件内部仍未逐实体检查，不能宣称整殿零干涉或传统榫卯完成。下载STEP/STL均为研究版，不是加工生产包。完整FCStd包内置全部CAD依赖，附参数、来源与检查记录。

在FreeCAD内置Python环境依次运行：

```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/build_buildings.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/validate_buildings.py
/Applications/FreeCAD.app/Contents/Resources/bin/python scripts/export_web.py
npm --prefix web run check
```

权威资产在`data/buildings/`、`docs/buildings/`和`assemblies/buildings/`。Params为实物毫米，OutputScale默认1:50，已检查1:100；不是两种历史规格。首版只验证默认解释及小幅参数扰动；更改结构跨度、屋架关系后须重建示意屋面轮廓和椽列拓扑并重新检查，不能把任意参数变化视为有史料依据的复原版本。

## 共享标准形制与建筑规格

45个案例件现为共享研究形制的建筑尺寸规格，连同2个通用默认规格共用七套原生FreeCAD形制。图录保留95个模型/规格入口，标准构件筛选为68项；规格详情显示共享形制、默认规格关联和独立出处。共享规格的FreeCAD下载使用ZIP，必须保留models/templates依赖，不能单独传递规格FCStd。见[共享约定](../docs/shared-templates.md)。

## 包络候选与辅助对象

对象角色筛选可分别浏览构件研究、未确认包络、关系辅助对象。ZG/DL/BG/FG-SHUA 及 ASM-006…009 可切换原包络和独立D级参数候选；候选只做研究对照。装配辅助对象默认隐藏，可在详情中打开蓝色半透明关系块；“显示全部”保留辅助开关状态。分角色清单与默认生产排除明细可下载。

生产版本共339个实例，研究场景349个；完整依赖ZIP内的研究资产不代表都应打印。检查新增候选、原研究资产及16个新旧候选包：FreeCAD Python 运行 `scripts/validate_envelopes.py --packages`；再执行 `npm --prefix web run check` 与 `python3 scripts/validate_printing_web.py --http`。浏览器工具不可操作时，不宣称已经完成交互验收。

四案SHUA及ASM-006至009均保留D1，并新增D2支承保护对照。D1标记接触待核；D2保留原接触足迹，仍为D级研究版本，不进入默认生产。候选预览、下载及网格按版本分别导出，默认仍显示原包络。接触报告链接位于资料列表；运行`validate_envelopes.py --require-protected --packages`检查16个新旧候选包及两个尺度。

## 实际浏览器回归

先启动本地服务，再运行`node scripts/browser_operations.mjs`（需本机Chrome，或YINGZAO_CHROME指定可执行文件）。使用临时独立配置、真实WebGL及鼠标/键盘事件，不接触日常浏览器资料。可设置YINGZAO_TEST_URL切换本地服务。测试包含九组装配、对象角色、四案D1/D2、辅助显隐、生产子集、分层、BOM关联、命名配置、实际ZIP下载字节校验、390px页面与整殿比较/剖切。报告reports/issues/16.json；截图reports/browser/。

原生下拉选择由测试设置值并发送change事件；其余操作使用Chrome输入事件。SwiftShader用于自动化WebGL，不能据此认证特定显卡性能或触控手势。
