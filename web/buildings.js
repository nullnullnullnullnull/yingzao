import * as THREE from 'three';
import { ModelViewer } from './viewer.js';
import { escapeHtml as esc, formatNumber as num } from './catalog.js';

class BuildingViewer extends ModelViewer {
  fit(direction = null) {
    if (!this.meshes.length) return;
    const box = new THREE.Box3();
    for (const mesh of this.meshes) box.expandByObject(mesh);
    const centre = box.getCenter(new THREE.Vector3());
    const d = direction || this.camera.position.clone().sub(this.controls.target).normalize();
    const u = new THREE.Vector3(0, 0, 1).cross(d).normalize();
    const v = d.clone().cross(u).normalize();
    const tanV = Math.tan(THREE.MathUtils.degToRad(this.camera.fov)/2);
    const tanH = tanV*this.camera.aspect;
    let distance = 1;
    for (const x of [box.min.x,box.max.x]) for (const y of [box.min.y,box.max.y]) for (const z of [box.min.z,box.max.z]) {
      const q = new THREE.Vector3(x,y,z).sub(centre);
      distance = Math.max(distance,q.dot(d)+Math.abs(q.dot(u))/tanH,q.dot(d)+Math.abs(q.dot(v))/tanV);
    }
    distance *= 1.12;
    this.controls.target.copy(centre);this.camera.position.copy(centre).addScaledVector(d,distance);
    this.camera.near = Math.max(.01,distance/1000);this.camera.far = distance*30;
    this.camera.updateProjectionMatrix();this.controls.update();
    this.ground.position.z = box.min.z-.1;this.grid.position.z = box.min.z-.2;
  }
}

const $ = id => document.getElementById(id);
const colors = ['#9c7250', '#b59061', '#b27e55', '#916347', '#ada079', '#b89c76', '#c2ad85', '#9caaa0'];
const visibleLayers = new Set([0, 1, 2, 3, 4]);
const viewers = {};
let registry, buildingId, data, selected = null, revision = 0, requestRevision = 0, syncing = false;
let leftId = new URLSearchParams(location.search).get('version') || 'FG-TALK';
const variants = () => data.variants;
const left = () => variants().find(v => v.id === leftId);
const right = () => variants().find(v => v.id !== leftId);
const changed = new Set();
const reasons = new Map();
const source = id => data.sources.find(s => s.id === id);
const sourceLink = id => source(id) ? `<a href="${esc(source(id).url)}" target="_blank" rel="noopener">${esc(id)}</a>` : esc(id);

function renderText() {
  $('building-name').textContent = data.name;
  $('building-code').textContent = '专题 / '+data.id;
  $('building-description').textContent = data.geometryScope || '木构研究复原，逐项标注缺失与推断';
  $('related-assembly').href = 'index.html#/assemblies/'+data.relatedAssembly;
  $('section-label').textContent = data.sectionLabel || '剖切：隐藏南半部';
  const classified = data.differences.members.some(m => Array.isArray(m.reasons));
  for (const option of $('highlight').options) option.disabled = !classified && ['assumed','dimensions','position','interpretation','topology'].includes(option.value);
  if ($('highlight').selectedOptions[0]?.disabled) $('highlight').value = 'normal';
  $('variant').innerHTML = variants().map(v => `<option value="${esc(v.id)}" ${v.id === leftId ? 'selected' : ''}>${esc(v.name)} / ${esc(v.id)}</option>`).join('');
  $('layers').innerHTML = left().layers.map((label, i) => `<label class="layer-toggle"><input type="checkbox" data-layer="${i}" ${visibleLayers.has(i) ? 'checked' : ''}><span class="layer-swatch" style="background:${colors[i]}" aria-hidden="true"></span>${esc(label)}</label>`).join('');
  $('difference-head').innerHTML = `<tr><th>参数 / 实物毫米</th><th>${esc(left().name)}</th><th>${esc(right().name)}</th><th>依据与解释</th></tr>`;
  const keys = Object.keys(left().parameters).filter(key => left().parameters[key].value !== right().parameters[key].value);
  $('difference-body').innerHTML = keys.map(key => {
    const a = left().parameters[key], b = right().parameters[key];
    return `<tr><td>${esc(a.description)}<small>${esc(key)}</small></td><td class="difference-value">${num(a.value)}<small>${esc(a.grade)} · ${esc(data.statusLabels[a.status])}</small></td><td class="difference-value">${num(b.value)}<small>${esc(b.grade)} · ${esc(data.statusLabels[b.status])}</small></td><td>${sourceLink(a.source)} / ${sourceLink(b.source)}<small>主版：${esc(a.locator)}<br>对照：${esc(b.locator)}</small></td></tr>`;
  }).join('');
  $('gap-list').innerHTML = data.gaps.map(g => `<article class="gap-card" id="gap-${esc(g.id)}" data-status="${esc(g.status)}"><span class="evidence-badge">${esc(g.id)} · ${esc(data.statusLabels[g.status])}</span><h3>${esc(g.title)}</h3><p>涉及：${esc(g.scope)}</p><p>本版处理：${esc(g.completion)}</p><p>后续解释：${esc(g.alternative)}</p><p>${sourceLink(g.source)} · ${esc(g.locator)}<br>版本：${g.versions.map(esc).join('、')}</p></article>`).join('');
  $('building-sources').innerHTML = data.sources.map(s => `<article class="building-source"><span class="model-code">${esc(s.id)}</span><h3>${esc(s.title)}</h3><p>${esc(s.role)} · ${esc(s.status)}</p><p>定位：${esc(s.locator)}</p><a href="${esc(s.url)}" target="_blank" rel="noopener">查看原文 / 资料入口 ↗</a></article>`).join('');
  $('building-downloads').innerHTML = variants().map(v => `<article class="building-download"><h3>${esc(v.name)} · v${esc(v.revision)}</h3><p>${v.instances.length}个模型实例；${v.intersectionCount}对主要木构未加工交叠。此数量是建模清单，历史总件数未核。</p><a class="primary-download" href="${esc(v.downloads.bundle)}" download>下载完整 FreeCAD 研究包</a><a href="${esc(v.downloads.step)}" download>STEP · 未加工</a><a href="${esc(v.downloads.stl)}" download>STL · 未加工</a><a href="${esc(v.downloads.members)}" download>构件清单与逐件标注</a><a href="${esc(v.downloads.evidence)}" download>参数、来源与缺口</a><a href="${esc(v.downloads.report)}" target="_blank" rel="noopener">数字检查 / 交叠记录</a><a href="${esc(v.downloads.exportReport)}" target="_blank" rel="noopener">导出与下载包检查</a><a href="${esc(v.downloads.notes)}" target="_blank" rel="noopener">研究说明</a><p class="check-result">源文件重开、两种缩尺、参数联动、STEP与实际ZIP重开已检查；未做结构力学及实物打印验证。</p></article>`).join('');
  $('version-summary').textContent = `${left().name}：${left().notes.join('')} 首版铺作内部、月梁轮廓、屋角与隐蔽接头含简化。示意屋面和椽列数量变更须重运行建模脚本。`;
  $('building-count').textContent = `${left().instances.length}个模型实例 · 1:50 · 原生源模型导出`;
}

function applyAppearance() {
  for (const [side, viewer] of Object.entries(viewers)) {
    const variant = side === 'left' ? left() : right();
    const byId = new Map(variant.instances.map(i => [i.id, i]));
    viewer.renderer.localClippingEnabled = true;
    for (const mesh of viewer.meshes) {
      const m = byId.get(mesh.userData.id);
      if (!m) { mesh.visible = false; continue; }
      mesh.visible = visibleLayers.has(m.layer);
      const mode = $('highlight').value;
      const color = (mode === 'inferred' && m.geometryGrade === 'D') || (mode === 'assumed' && (Object.values(m.properties?.dimensions || {}).some(p => p.grade === 'D') || m.properties?.position?.status === 'inferred')) ? '#c97b38' : ((mode === 'difference' && changed.has(m.id)) || reasons.get(m.id)?.includes(mode)) ? '#9771ad' : colors[m.layer];
      mesh.userData.baseColor = color;
      mesh.material.color.set(color);
      // X positive is model south. This is renderer clipping of CAD meshes.
      mesh.material.clippingPlanes = $('section').checked ? [new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0)] : [];
      mesh.material.needsUpdate = true;
      for (const edge of mesh.children) { edge.material.clippingPlanes = mesh.material.clippingPlanes; edge.material.needsUpdate = true; }
    }
    if (selected) viewer.select(selected);
  }
}

function selectMember(id) {
  selected = id;
  const a = left().instances.find(i => i.id === id), b = right().instances.find(i => i.id === id);
  if (!a) return;
  const scale = left().parameters.OutputScale.value;
  const dims = [0, 1, 2].map(i => (a.bounds[i+3] - a.bounds[i]) / scale);
  const delta = b ? Math.max(...a.bounds.map((v, i) => Math.abs(v - b.bounds[i]))) / scale : NaN;
  $('member-detail').innerHTML = `<p class="member-code">${esc(id)}</p><p><strong>${esc(a.name)}</strong> · ${esc(left().layers[a.layer])}</p><p>形状依据：${esc(a.geometryGrade)}；尺寸依据：${esc(a.dimensionGrade)}。${a.sources.map(sourceLink).join(' / ')}</p><p>${esc(a.notes)}</p><p>模型外包尺寸：${dims.map(num).join(' × ')} mm（实物尺度换算，含推断；不是新增实测值）。<br>两版最大包围盒坐标差：${num(delta)} mm，包含位置与尺寸变化。</p><p>待核项：${a.gaps.map(id => `<a href="#gap-${esc(id)}">${esc(id)} · ${esc(data.gaps.find(g => g.id === id)?.title || '')}</a>`).join(' / ')}</p>`;
  if (a.properties) $('member-detail').innerHTML += `<p>轮廓：${esc(a.properties.outline?.grade)}；位置：${esc(a.properties.position?.grade)} / ${esc(a.properties.position?.status)}；连接：${esc(a.properties.connection?.grade)} / ${esc(a.properties.connection?.status)}。</p><div class="table-scroll"><table class="building-table"><thead><tr><th>尺寸属性</th><th>实物值</th><th>证据</th></tr></thead><tbody>${Object.entries(a.properties.dimensions || {}).map(([key,p]) => `<tr><td>${esc(p.description)}<small>${esc(key)}</small></td><td>${num(p.value)} ${esc(p.unit)}</td><td>${esc(p.grade)} · ${esc(p.status)}<br>${sourceLink(p.source)} · ${esc(p.locator)}</td></tr>`).join('')}</tbody></table></div>`;
  applyAppearance();
}

function syncCameras(side) {
  if (syncing || !$('compare').checked || !viewers.left || !viewers.right) return;
  syncing = true;
  const a = viewers[side], b = viewers[side === 'left' ? 'right' : 'left'];
  b.camera.position.copy(a.camera.position); b.camera.quaternion.copy(a.camera.quaternion);
  b.camera.near = a.camera.near; b.camera.far = a.camera.far;
  b.controls.target.copy(a.controls.target); b.camera.updateProjectionMatrix(); b.controls.update();
  syncing = false;
}

async function loadSide(side, variant, seq) {
  $(side+'-title').textContent = variant.name;
  $(side+'-fallback').src = variant.preview;
  try {
    if (!viewers[side]) {
      viewers[side] = new BuildingViewer($(side+'-view'), selectMember);
      viewers[side].controls.addEventListener('change', () => syncCameras(side));
    }
    await viewers[side].load(variant, true);
    if (seq !== revision) return;
    $(side+'-view').hidden = false; $(side+'-fallback').hidden = true; $(side+'-error').hidden = true;
    viewers[side].explode(Number($('building-explode').value)/100);
    applyAppearance();
  } catch (error) {
    if (seq !== revision) return;
    $(side+'-view').hidden = true; $(side+'-fallback').hidden = false;
    $(side+'-error').hidden = false; $(side+'-error').textContent = '3D暂不可用，显示源模型投影。资料对照与下载仍可使用。';
    console.error(error);
  }
}

async function loadModels() {
  const seq = ++revision;
  $('right-panel').hidden = !$('compare').checked;
  $('building-views').classList.toggle('comparing', $('compare').checked);
  await loadSide('left', left(), seq);
  if ($('compare').checked && seq === revision) await loadSide('right', right(), seq);
  if (seq === revision) {
    for (const viewer of Object.values(viewers)) viewer.resize();
    syncCameras('left');
  }
}

$('variant').addEventListener('change', async () => {
  leftId = $('variant').value; selected = null;
  history.replaceState(null, '', `?building=${encodeURIComponent(buildingId)}&version=${encodeURIComponent(leftId)}`);
  $('member-detail').textContent = '点击模型中的构件，查看稳定编号、形状依据与待核项。';
  renderText(); await loadModels();
});
$('compare').addEventListener('change', loadModels);
$('highlight').addEventListener('change', applyAppearance);
$('section').addEventListener('change', applyAppearance);
$('layers').addEventListener('change', event => {
  const i = Number(event.target.dataset.layer);
  if (event.target.checked) visibleLayers.add(i); else visibleLayers.delete(i);
  applyAppearance();
});
for (const [button, all] of [['wood-only', false], ['all-layers', true]]) $(button).addEventListener('click', () => {
  visibleLayers.clear(); left().layers.forEach((_, i) => { if (all || i < 5) visibleLayers.add(i); });
  document.querySelectorAll('[data-layer]').forEach(input => { input.checked = visibleLayers.has(Number(input.dataset.layer)); });
  applyAppearance();
});
$('building-explode').addEventListener('input', () => {
  $('explode-output').textContent = $('building-explode').value+'%';
  for (const viewer of Object.values(viewers)) viewer.explode(Number($('building-explode').value)/100);
});
document.querySelectorAll('[data-building-view]').forEach(button => button.addEventListener('click', () => {
  for (const viewer of Object.values(viewers)) viewer.setView(button.dataset.buildingView);
  document.querySelectorAll('[data-building-view]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
}));

async function loadBuilding(id, version) {
  const request = ++requestRevision;
  const entry = registry.buildings.find(b => b.id === id);
  const response = await fetch(entry.data);
  if (!response.ok) throw new Error(`专题读取失败 ${response.status}`);
  const loaded = await response.json();
  if (request !== requestRevision) return;
  buildingId = id; data = loaded;
  leftId = data.variants.some(v => v.id === version) ? version : entry.defaultVariant;
  selected = null; changed.clear(); reasons.clear();
  data.differences.members.forEach(m => { if (m.changed) changed.add(m.id); reasons.set(m.id,m.reasons || []); });
  $('member-detail').textContent = '点击模型中的构件，查看逐属性证据与待核项。';
  $('building').value = id;
  history.replaceState(null,'',`?building=${encodeURIComponent(id)}&version=${encodeURIComponent(leftId)}`);
  renderText(); $('building-content').hidden = false; $('loading').hidden = true;
  await loadModels();
}
$('building').addEventListener('change', () => loadBuilding($('building').value));
try {
  registry = await (await fetch('generated/buildings/registry.json')).json();
  $('building').innerHTML = registry.buildings.map(b => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('');
  const requested = new URLSearchParams(location.search).get('building');
  await loadBuilding(registry.buildings.some(b => b.id === requested) ? requested : registry.defaultBuilding, leftId);
} catch (error) {
  $('loading').textContent = '专题数据暂未读取成功。请通过本地HTTP服务打开，并确认已运行 scripts/export_web.py。';
  console.error(error);
}
