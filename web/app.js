import { ModelViewer } from './viewer.js';
import { kinds, kindNames, filterParts, escapeHtml as esc, formatNumber as number, parseRoute } from './catalog.js';

const $ = id => document.getElementById(id);
const state = { mode: 'parts', role: 'all', kind: 'all', asset: 'all', tradition: 'all', query: '', tab: 'primary', selected: null, instance: null, preview: false, productionProfile: null, researchVersion: null };
let catalog, viewer, revision = 0;
let noticeTimer;
function toast(message) { $('toast').textContent = message; $('toast').hidden = false; clearTimeout(noticeTimer); noticeTimer = setTimeout(() => { $('toast').hidden = true; }, 3500); }
const item = () => state.mode === 'assemblies' ? catalog.assemblies.find(a => a.id === state.selected) : catalog.parts.find(p => p.id === state.selected);
const viewItem = () => { const base=item(); const profile=base?.production?.profiles.find(p=>p.id===state.productionProfile); const candidate=base?.researchVersions?.find(v=>v.id===state.researchVersion); return candidate ? {...base,...candidate,id:base.id,researchVersions:base.researchVersions} : profile ? {...base,instances:profile.instances,bounds:profile.bounds,preview:profile.preview,status:`生产试样 · 总间隙 ${number(profile.gapMm)} mm · 未实物校准`} : base; };


function renderCards() {
  const assembly = state.mode === 'assemblies';
  const items = assembly ? catalog.assemblies : filterParts(catalog.parts, state);
  $('model-grid').classList.toggle('assembly-grid', assembly);
  $('result-count').textContent = assembly ? `${items.length} 个设计` : `${items.length} / ${catalog.parts.length} 个构件`;
  $('model-grid').innerHTML = items.length ? items.map(model => `
    <button class="model-card ${assembly ? 'assembly-card' : ''} ${model.id === state.selected ? 'selected' : ''}" data-model="${esc(model.id)}" aria-pressed="${model.id === state.selected}">
      <span class="card-image"><img src="${esc(model.thumbnail)}" alt="" loading="lazy"></span>
      <span class="card-copy"><span class="card-code">${esc(model.id)}</span><strong class="card-name">${esc(model.name)}</strong>
      <span class="card-meta"><span class="type-label">${assembly ? model.instances.length + ' 个构件实例' : esc(model.assetClass)}</span><span>${assembly ? '数字研究装配' : esc(model.status)}</span></span></span>
    </button>`).join('') : '<div class="empty-state"><strong>没有找到匹配的构件</strong>试试其他名称、编号或筛选条件。<br><button data-clear>清除筛选</button></div>';
  $('categories').innerHTML = kinds.map(([key, label]) => `<button type="button" data-kind="${key}" aria-pressed="${state.kind === key}" class="${state.kind === key ? 'active' : ''}">${label}<span>${filterParts(catalog.parts, { kind: key }).length}</span></button>`).join('');
}

function renderTabs() {
  const tabs = [[ 'primary', state.mode === 'assemblies' ? '构件清单' : '尺寸参数' ], ['sources', '文献依据'], ['downloads', '模型下载'], ...(catalog.printing ? [['production','打印生产']] : [])];
  $('detail-tabs').innerHTML = tabs.map(([key, label]) => `<button role="tab" id="tab-${key}" aria-controls="detail-content" aria-selected="${state.tab === key}" tabindex="${state.tab === key ? 0 : -1}" data-tab="${key}">${label}</button>`).join('');
  $('detail-content').setAttribute('aria-labelledby', `tab-${state.tab}`);
}

function renderDetailContent() {
  const model = viewItem();
  if (!model) return;
  renderTabs();
  if (state.tab === 'production') {
    renderProduction(model);
  } else if (state.tab === 'sources') {
    const sourceIndex = model.id.startsWith('ASM') || model.id.startsWith('SP') ? 1 : 0;
    const references = model.sourceReferences || [catalog.sources[sourceIndex]];
    $('detail-content').innerHTML = `<h3>文献定位</h3><div class="source-title">${esc(model.sourcePages)}</div>${references.map(ref => `<p><a class="inline-link" href="${esc(ref.url)}" target="_blank" rel="noopener">查阅${esc(ref.title)}</a></p>`).join('')}<p class="parameter-note">依据编号：${esc(model.evidence)}。条文核验与形制考证分别记录。</p>${model.researchDoc ? `<p><a class="inline-link" href="${esc(model.researchDoc)}" target="_blank" rel="noopener">查看逐项尺寸依据与集中核实清单</a></p>` : ""}${model.caseEvidence ? `<h3>尺寸依据分级</h3><p class="parameter-note">A 实测转引 · B 文献复原 · C 图线推导 · D 暂拟。尺寸单位为实物毫米，输出缩尺独立。</p><table class="param-table"><thead><tr><th>参数</th><th>值 / 级别</th><th>依据</th></tr></thead><tbody>${Object.entries(model.caseEvidence).map(([key,p]) => `<tr><td>${esc(key)}</td><td>${number(p.value)} ${esc(p.unit)} / ${esc(p.grade)}</td><td>${esc(p.source)}<br>${esc(p.note)}</td></tr>`).join("")}</tbody></table>` : ""}<h3>推定与待考证内容</h3><ul class="assumption-list">${model.assumptions.map(note => `<li>${esc(note)}</li>`).join('')}</ul><p style="margin-top:18px"><a class="inline-link" href="${esc(model.notes)}" target="_blank" rel="noopener">查看完整构件说明</a></p>`;
  } else if (state.tab === 'downloads') {
    const assembly = state.mode === 'assemblies';
    const links = assembly && state.researchVersion ? [['bundle','D级候选装配依赖包','ZIP · 含原研究源件']] : assembly ? [['bundle', 'FreeCAD 装配包', 'ZIP · 含全部源件'], ['step', '整体 STEP', `${model.instances.length} 个独立实体`], ['bom', '研究场景清单（含辅助对象）', 'JSON'], ...(model.downloads.stlBundle ? [['stlBundle', '加工后逐件 STL', 'ZIP · 毫米'], ['machining', '加工记录', 'JSON']] : [])] : [[model.downloads.bundle ? 'bundle' : 'FCStd', model.downloads.bundle ? 'FreeCAD 规格依赖包' : 'FreeCAD 源模型', model.downloads.bundle ? 'ZIP · 含全部源依赖' : '.FCStd'], ['step', 'STEP 交换文件', '.step'], ['stl', 'STL 网格文件', '.stl · 毫米']];
    $('detail-content').innerHTML = `<h3>${state.researchVersion ? 'D级参数候选 · 非实测复原' : '数字研究版 · 无生产补偿'}</h3><div class="download-list">${links.map(([key, label, suffix], index) => `<a class="download-link ${index === 0 ? 'primary' : ''}" href="${esc(model.downloads[key])}" download><span>${label}</span><span>${suffix}</span></a>`).join('')}</div><p class="parameter-note">${assembly ? (state.researchVersion ? '保留全部目录，在 FreeCAD 中打开 assemblies/'+esc(model.id)+'/candidates/'+esc(state.researchVersion)+'/'+esc(model.id)+'-candidate.FCStd。' : '解压并保留目录结构，在 FreeCAD 中打开 assemblies/' + esc(model.id) + '/' + esc(model.id) + '.FCStd。') : (model.template ? '此下载为未加工参数模板；实际装配切口保留在设计文件中，加工后逐件 STL 请到相应斗拱设计下载。' : '尺寸参数在 FreeCAD 源模型中修改并重计算。')}当前导出用于研究展示，尚未进行实物打印验证。</p>`;
    if (model.sharedTemplate) $('detail-content').innerHTML += `<p class="parameter-note">此件为 ${esc(model.sharedTemplate.role)}，共享 ${esc(model.sharedTemplate.id)}。必须解压完整依赖包，在原规格文件的Params修改尺寸；源码记录在 models/templates。建筑尺寸和证据独立保留。</p>`;
    if (assembly && model.production && !state.researchVersion) $('detail-content').innerHTML += productionDownloads(model);
  } else if (state.mode === 'assemblies') {
    $('detail-content').innerHTML = `${model.researchDoc ? `<p class="model-scope">实物案例研究复原 · 轴位、暂拟尺寸及隐藏榫卯待核实。<a class="inline-link" href="${esc(model.researchDoc)}" target="_blank" rel="noopener">尺寸依据与核实清单</a></p>` : ""}<div class="bom-summary"><span>${model.componentBom?.length ?? model.bom.length} 种构件源件 / ${model.auxiliaryBom?.length || 0} 种辅助对象</span><span>${model.instances.filter(i=>i.objectRole!=='relationship_proxy').length} 个构件/包络实例</span><span>${model.inventoryMatched ? '清单数量已核对' : model.physicalUnit === 'mm' ? '建模清单 · 历史件数待核' : '点击名称可定位'}</span></div>${model.layers.map((name, layer) => {
      return `<p class="bom-group">${esc(name)}</p>${model.instances.filter(instance => instance.layer === layer).map(instance => `<div class="bom-row ${state.instance === instance.id ? 'selected' : ''}"><label><input type="checkbox" data-visible="${esc(instance.id)}" aria-label="显示${esc(instance.name)}" ${!viewer || viewer.isVisible(instance.id) ? 'checked' : ''}></label><button data-instance="${esc(instance.id)}">${esc(instance.name)}</button><small>${esc(instance.part)}${instance.objectRole==='relationship_proxy' ? ' · 辅助' : instance.objectRole==='envelope' ? ' · 包络' : ''}</small></div>`).join('')}`;
    }).join('')}`;
  } else {
    $('detail-content').innerHTML = `<p class="model-scope">对象角色：${esc(model.objectRole)} · ${esc(model.evidenceScope)}<br><strong>${esc(model.tradition)}</strong><br>${esc(model.geometryScope)}</p>${model.sharedTemplate ? `<p class="model-scope"><strong>${esc(model.sharedTemplate.role)}</strong> · 共享形制 ${esc(model.sharedTemplate.id)}<br>本编号保留独立尺寸和出处；FreeCAD使用同一参数形制。${model.sharedTemplate.default_spec !== model.id ? `<a class="inline-link" href="#/parts/${esc(model.sharedTemplate.default_spec)}">查看形制参考规格</a>` : "本件为该形制的参考规格。"}${model.sharedTemplate.evidence_scope ? `<br>${esc(model.sharedTemplate.evidence_scope)}` : ""}</p>` : ''}<table class="param-table"><thead><tr><th scope="col">参数</th><th scope="col">当前值</th><th scope="col">单位</th></tr></thead><tbody>${model.parameters.map(parameter => `<tr><td title="${esc(parameter.key + '：' + parameter.description)}">${esc(parameter.label)}</td><td>${number(parameter.value)}</td><td>${esc(parameter.unit)}</td></tr>`).join('')}</tbody></table><p class="parameter-note">当前为只读参数。${model.id === 'SP-001' ? '长度参数 72 为双头原型长度，截取后的实际长度为 52 材分。' : ''}${esc(model.scaleNote)}实际模型外包尺寸见上方。</p>`;
  }
  if (model.researchVersions) $('detail-content').insertAdjacentHTML('afterbegin', `<div class="production-actions"><button data-research-variant="baseline" aria-pressed="${!state.researchVersion}">原包络研究版</button>${model.researchVersions.map(v=>`<button data-research-variant="${esc(v.id)}" aria-pressed="${state.researchVersion===v.id}">${esc(v.name)}</button>`).join('')}</div><p class="parameter-note">${model.contactWarning ? esc(model.contactWarning) : '候选全部新增轮廓参数为D级试探；不代表完整历史形制，不进入默认生产。'}</p>`);
  if (state.mode==='assemblies' && model.instances.some(i=>i.objectRole==='relationship_proxy')) $('detail-content').insertAdjacentHTML('afterbegin', `<label><input type="checkbox" data-helpers ${viewer?.helpersVisible ? 'checked' : ''}>显示关系辅助对象（蓝色半透明，非真实梁架）</label>`);
  if (model.downloads.roleInventory) $('detail-content').insertAdjacentHTML('beforeend', `<p><a class="inline-link" href="${esc(model.downloads.roleInventory)}" download>分角色清单：构件/包络与关系辅助对象</a></p>`);
}

function productionDownloads(model) {
  const p=model.production;
  return `<h3>生产试样 · 按装配实例下载</h3><p class="parameter-note">${esc(p.warning)}</p>${p.excludedInstances?.length ? `<p class="parameter-note">排除：${p.excludedInstances.map(i=>esc(i.instance+' / '+i.part+'：'+i.reason)).join('；')}</p>` : ''}<div class="download-list"><a class="download-link" href="${esc(p.downloads.bundle)}" download><span>参数化 FreeCAD 生产包</span><span>默认生产子集；含0与0.20mm文件及研究依赖</span></a>${p.profiles.map(v=>`<a class="download-link" href="${esc(v.downloads.stlBundle)}" download><span>${esc(v.name)} · 逐件STL</span><span>总间隙 ${number(v.gapMm)}mm / 缩尺倍数 ${number(v.scaleFactor)}</span></a><a class="download-link" href="${esc(v.downloads.step)}" download><span>${esc(v.name)} · STEP</span><span>毫米</span></a>`).join('')}</div>`;
}
function renderProduction(model) {
  const cal=`<p>暂定FDM · ${number(catalog.printing.process?.nozzle_diameter_mm || .4)}mm喷嘴 · ${number(catalog.printing.process?.layer_height_mm || .2)}mm层高；设备、材料及实际线宽未定，未实测校准。</p><p><a href="${esc(catalog.printing.calibrationGuide || catalog.printing.notes)}" target="_blank" rel="noopener">工艺与实物测量流程</a> · <a href="${esc(catalog.printing.featureGuide || catalog.printing.notes)}" target="_blank" rel="noopener">339实例薄壁筛查与8件预警</a></p><h3>阶梯配合试样</h3><p>直槽、交叉口、矩形栓盲孔、斜面支承，各0/0.1/0.2/0.3mm，共${catalog.printing.calibrationCount}对。</p><p><a class="inline-link" href="${esc(catalog.printing.calibrationBundle)}" download>下载试样 FreeCAD / STL 完整包</a></p><p><a class="inline-link" href="${esc(catalog.printing.notes)}" target="_blank" rel="noopener">参数定义、命名配置及使用方法</a></p>`;
  if (!model.production) {
    if (model.objectRole && model.objectRole!=='component_research') { $('detail-content').innerHTML='<h3>默认生产已排除</h3><p>关系辅助对象与未核完整形制的包络仅供研究。候选不自动加入生产；研究源文件可从模型下载取得。</p>'+cal; return; }
    const uses=model.productionUses || [];
    $('detail-content').innerHTML=`<h3>按装配实例生成生产件</h3><p>此处单件是数字研究源件。生产补偿依赖具体接口，不能把未加工模板统一缩小后使用。</p>${uses.length ? `<p>此构件用于${uses.length}个实例，可到对应装配的“打印生产”查看与下载：</p><ul>${uses.map(u=>`<li><a class="inline-link" href="#/assemblies/${esc(u.assembly)}">${esc(u.assembly)} / ${esc(u.instance)}</a></li>`).join('')}</ul>` : '<p class="model-scope">尚无已登记的装配配合上下文，保留原版，不自动添加间隙。</p>'}${cal}`;
    return;
  }
  const p=model.production; const active=p.profiles.find(v=>v.id===state.productionProfile);
  const regional=p.regionalStrategies?.length ? `<details class="parameter-note"><summary>${p.regionalStrategies.length}个专项配合区域 · 查看加工分配</summary><p>工程让位，不是历史榫卯定论。部分内部搭接改加工对件以保留构件连续性；请成套使用同一版本的实例STL。</p><table class="param-table"><thead><tr><th>区域</th><th>加工实例 / 对件</th><th>本区让位</th></tr></thead><tbody>${p.regionalStrategies.map(r=>`<tr><td>${esc(r.interface)}</td><td>${esc(r.part)} / ${esc(r.counterpart)}${r.originalPart && r.originalPart!==r.part ? `<small>原自动分配：${esc(r.originalPart)}</small>` : ''}</td><td>${active ? number(active.gapMm*r.gapFraction)+' mm' : '总间隙 × '+number(r.gapFraction)}</td></tr>`).join('')}</tbody></table></details>` : '';
  $('detail-content').innerHTML=`<h3>参数化打印配合</h3><p class="model-scope">当前显示：${active ? `${esc(active.name)} · 总间隙 ${number(active.gapMm)} mm` : state.researchVersion ? 'D级候选研究 · 不进入生产' : '数字研究版 · 无生产补偿'}</p><p>${esc(p.definition)}示例：10mm榫头配10mm卯口，设置0.2mm时，双侧各收0.1mm，啮合处榫宽为9.8mm。</p><div class="production-actions"><button data-print-variant="research" aria-pressed="${!active}">预览数字原版</button>${p.profiles.map(v=>`<button data-print-variant="${esc(v.id)}" aria-pressed="${active?.id===v.id}">预览 ${number(v.gapMm)}mm 试样${v.id==='gap020' ? '' : ' / '+esc(v.id)}</button>`).join('')}</div><table class="param-table"><tbody><tr><th>补偿侧面区域</th><td>${p.summary.supported_planar_transverse_wall || 0}</td></tr><tr><th>承压/斜承面保护</th><td>${p.summary.protected_bearing_or_inclined_seat || 0}</td></tr><tr><th>局部补偿待专项处理</th><td>${p.summary.pending_native_boolean_limit || 0}</td></tr><tr><th>止挡/待人工确认</th><td>${p.summary.protected_axial_stop_or_unclassified || 0}</td></tr>${p.profiles.map(v=>`<tr><th>${esc(v.name)}插入路径待核</th><td>${v.pendingPairPaths===null ? '未执行该配置的路径检查' : v.pendingPairPaths+' 对'}</td></tr>`).join('')}</tbody></table><p class="parameter-note">在FreeCAD的PrintProfile修改FitClearanceMm；默认0，0.20mm文件仅为试样配置。修改后必须重导出。薄壁启发式预警不等于工艺合格；仍需按实际线宽、方向和切片检查，未做全局收缩或象脚补偿。盲孔余量仅在明确登记的接口使用；现有装配没有登记盲孔，PIN试样另有演示。切口按区域分配间隙并保留局部边缘让位；专项区域使用受控圆角让位，具体加工实例见下表。</p><p>${esc(p.warning)}</p><p><a class="inline-link" href="${esc(p.downloads.interfaces)}" target="_blank" rel="noopener">接口、插入方向及保护记录</a> · <a class="inline-link" href="${esc(p.downloads.report)}" target="_blank" rel="noopener">数字检查与薄壁候选</a></p>${regional}${productionDownloads(model)}${cal}`;
}

function selectInstance(id) {
  const instance = item()?.instances?.find(instance => instance.id === id);
  if (!instance) return;
  state.instance = id;
  viewer?.setVisible(id, true);
  viewer?.select(id);
  $('selected-instance').hidden = false;
  $('selected-instance').innerHTML = `<span>${state.productionProfile ? '生产实例关联源模板：' : ''}${esc(instance.name)} · ${esc(instance.part)}</span><button data-open-part="${esc(instance.part)}">查看构件</button>`;
  if (state.tab === 'primary') renderDetailContent();
}

async function renderSelection() {
  const current = ++revision;
  const model = viewItem();
  if (!model) return;
  $('inspector').scrollTop = 0;
  $('detail-content').scrollTop = 0;
  state.instance = null;
  state.preview = false;
  $('viewer').hidden = false;
  $('preview-image').hidden = true;
  $('toggle-preview').textContent = '查看三视图';
  $('preview-image').src = model.preview;
  $('preview-image').alt = `${model.name}的等轴图与三视图`;
  $('viewer-label').textContent = state.researchVersion ? 'D级候选研究 · 非实测复原' : state.productionProfile ? '生产试样 · 配合补偿' : '数字研究版 · 无生产补偿';
  $('viewer-notice').hidden = true;
  $('detail-code').textContent = `${model.id} / v${model.version}`;
  $('detail-name').textContent = model.name;
  $('detail-status').textContent = model.status;
  $('dimensions').innerHTML = `<span>外包尺寸 · mm</span><strong>${model.bounds.map(number).join(' × ')}</strong>`;
  const assembly = state.mode === 'assemblies';
  $('assembly-tools').hidden = !assembly;
  $('selected-instance').hidden = true;
  $('explode').value = 0;
  $('explode-value').textContent = '0%';
  $('inspector').setAttribute('aria-busy', 'true');
  renderDetailContent();
  document.title = `${model.name} · 营造`;
  document.querySelectorAll('[data-view]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === 'iso')));
  try {
    if (!viewer) viewer = new ModelViewer($('viewer'), selectInstance);
    await viewer.load(model, assembly);
  } catch (error) {
    if (current !== revision) return;
    $('preview-image').hidden = false;
    $('viewer').hidden = true;
    state.preview = true;
    $('viewer-label').textContent = '模型视图';
    $('toggle-preview').textContent = '重试 3D';
    $('viewer-notice').textContent = '3D 预览暂不可用，已显示模型视图。';
    $('viewer-notice').hidden = false;
    console.error(error);
  } finally {
    if (current === revision) { $('inspector').setAttribute('aria-busy', 'false'); renderDetailContent(); }
  }
}

function renderAbout() {
  $('about-page').innerHTML = `<div class="about-grid"><article class="about-card"><h2>以材为祖</h2><p>以《营造法式》为依据，逐步整理中国古建筑的基础构件与斗拱设计，通过数字模型理解尺度、形制与构件之间的关系。</p><p>目前收录 ${catalog.parts.length} 个模型与尺寸规格及 ${catalog.assemblies.length} 个研究装配。比例示意物、标准构件与专用模型分别标识。</p></article><article class="about-card"><h2>从源模型到图录</h2><p>所有模型与装配均使用 FreeCAD 创建。此处展示从已保存源文件导出的几何与参数，网页用于只读浏览。</p><p>所有成果仍有各自的研究边界；数字检查通过，不代表历史形制与实物打印已经完成验证。</p></article><article class="about-card wide"><h2>文献与核验记录</h2><p>条文、扫描页、几何解释及实物验证分别记录。具体采用的尺寸和假设，请查看各模型的“文献依据”。</p><div>${catalog.sources.map(source => `<a href="${esc(source.url)}" target="_blank" rel="noopener">${esc(source.title)}</a>`).join('')}</div><div>${catalog.docs.map(doc => `<a href="${esc(doc.url)}" target="_blank" rel="noopener">${esc(doc.title)}</a>`).join('')}</div><div class="scan-grid">${catalog.scans.map(scan => `<a href="${esc(scan.url)}" target="_blank" rel="noopener"><img src="${esc(scan.url)}" loading="lazy" alt="${esc(scan.name)} 扫描原页">${esc(scan.name)}</a>`).join('')}</div></article></div>`;
}

async function route() {
  const previous = state.mode;
  const parsed = parseRoute(location.hash);
  state.mode = parsed.section;
  document.querySelectorAll('[data-nav]').forEach(link => {
    const active = link.dataset.nav === state.mode;
    link.classList.toggle('active', active);
    if (active) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
  });
  const about = state.mode === 'about';
  $('workspace').hidden = about;
  $('about-page').hidden = !about;
  $('page-title').textContent = about ? '循文溯源，观构知法。' : state.mode === 'assemblies' ? '由构成组，见其法式。' : '一材一构，见营造。';
  $('page-description').textContent = about ? '关于模型、文献依据，以及这个项目的研究边界。' : state.mode === 'assemblies' ? '从单个构件走向组合，观察每一层的承接关系。' : '从基础构件到整组斗拱，读懂木构之间的关系。';
  if (about) { renderAbout(); document.title = '关于项目 · 营造'; return; }
  const models = state.mode === 'assemblies' ? catalog.assemblies : catalog.parts;
  const defaultId = state.mode === 'assemblies' ? models[0]?.id : 'DOU-004';
  const targetId = parsed.id || defaultId;
  if (!models.some(model => model.id === targetId)) { toast('没有找到该模型，已显示默认模型。'); }
  const id = models.find(model => model.id === targetId)?.id || defaultId;
  const changed = state.selected !== id || previous !== state.mode;
  state.selected = id;
  if (changed) { state.tab = 'primary'; state.productionProfile = null; state.researchVersion = null; }
  $('search-row').hidden = state.mode === 'assemblies';
  $('categories').hidden = state.mode === 'assemblies';
  $('tradition-row').hidden = state.mode === 'assemblies';
  $('role-row').hidden = state.mode === 'assemblies';
  $('library-title').textContent = state.mode === 'assemblies' ? '斗拱设计' : '构件图录';
  renderCards();
  if (changed) await renderSelection();
  else viewer?.resize();
}

document.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button || !catalog) return;
  if (button.dataset.model) {
    location.hash = `/${state.mode}/${button.dataset.model}`;
    if (matchMedia('(max-width:850px)').matches) $('inspector').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
  } else if (button.dataset.researchVariant) { state.researchVersion=button.dataset.researchVariant==='baseline' ? null : button.dataset.researchVariant; state.productionProfile=null; renderSelection().catch(error=>{console.error(error);toast('候选载入失败');});
  } else if (button.dataset.printVariant) { state.researchVersion=null; state.productionProfile = button.dataset.printVariant === 'research' ? null : button.dataset.printVariant; renderSelection().catch(error => { console.error(error); toast('生产试样载入失败'); }); } else if (button.dataset.kind) { state.kind = button.dataset.kind; renderCards(); }
  else if (button.hasAttribute('data-clear')) { state.kind = state.asset = state.tradition = state.role = 'all'; $('role-filter').value='all'; state.query = ''; $('search').value = ''; $('asset-filter').value = 'all'; $('tradition-filter').value = 'all'; renderCards(); }
  else if (button.dataset.tab) { state.tab = button.dataset.tab; renderDetailContent(); $('detail-tabs').querySelector('[aria-selected=true]').focus({ preventScroll: true }); }
  else if (button.dataset.view) {
    viewer?.setView(button.dataset.view);
    document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
  } else if (button.dataset.instance) selectInstance(button.dataset.instance);
  else if (button.dataset.openPart) {
    state.kind = state.asset = state.tradition = state.role = 'all'; $('role-filter').value='all'; state.query = ''; $('search').value = ''; $('asset-filter').value = 'all'; $('tradition-filter').value = 'all';
    location.hash = `/parts/${button.dataset.openPart}`;
  }
});
$('search').addEventListener('input', event => { state.query = event.target.value; renderCards(); });
document.querySelector('.skip-link').addEventListener('click', event => {
  event.preventDefault(); $('main').focus(); $('main').scrollIntoView({ block: 'start' });
});
$('tradition-filter').addEventListener('change', event => { state.tradition = event.target.value; renderCards(); });
$('role-filter').addEventListener('change',event=>{state.role=event.target.value;renderCards();});
$('asset-filter').addEventListener('change', event => { state.asset = event.target.value; renderCards(); });
$('reset-view').addEventListener('click', () => { viewer?.setView('iso'); document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === 'iso'))); });
$('explode').addEventListener('input', event => { const value = Number(event.target.value); $('explode-value').textContent = `${value}%`; viewer?.explode(value / 100); });
$('show-all').addEventListener('click', () => { viewer?.showAll(); if (state.tab === 'primary') renderDetailContent(); });
$('detail-content').addEventListener('change', event => { if (event.target.hasAttribute('data-helpers')) {viewer?.setHelpersVisible(event.target.checked);renderDetailContent();} else if (event.target.dataset.visible) viewer?.setVisible(event.target.dataset.visible, event.target.checked); });
$('detail-tabs').addEventListener('keydown', event => {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  event.preventDefault();
  const tabs = [...$('detail-tabs').querySelectorAll('button')];
  let index = tabs.indexOf(event.target);
  index = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
  state.tab = tabs[index].dataset.tab; renderDetailContent(); $('detail-tabs').querySelector('[aria-selected=true]').focus();
});
$('toggle-preview').addEventListener('click', async () => {
  if ($('viewer-notice').hidden === false && state.preview) { await renderSelection(); return; }
  state.preview = !state.preview;
  $('preview-image').hidden = !state.preview;
  $('viewer').hidden = state.preview;
  $('toggle-preview').textContent = state.preview ? '返回 3D' : '查看三视图';
  $('viewer-label').textContent = state.preview ? '三视图 / 等轴图' : '3D 模型';
  if (!state.preview) viewer?.resize();
});
window.addEventListener('hashchange', () => route().catch(error => { console.error(error); toast('页面载入失败，请刷新重试。'); }));
try {
  const response = await fetch('./generated/catalog.json');
  if (!response.ok) throw new Error('请先运行项目的网页数据导出脚本。');
  catalog = await response.json();
  $('tradition-filter').innerHTML = '<option value="all">全部体系</option>' + [...new Set(catalog.parts.map(p => p.tradition))].sort().map(value => `<option value="${esc(value)}">${esc(value)}</option>`).join('');
  $('stats').innerHTML = [[catalog.parts.length, '模型与规格'], [catalog.parts.filter(p => p.assetClass === '标准构件').length, '标准构件'], [catalog.assemblies.length, '斗拱设计']].map(([value, label]) => `<div class="stat"><strong>${value}</strong><span>${label}</span></div>`).join('');
  await route();
} catch (error) {
  $('model-grid').innerHTML = `<p class="fatal-error">图录载入失败。${esc(error.message)} 请检查本地服务与生成数据后重试。</p>`;
  $('inspector').hidden = true;
  console.error(error);
}
