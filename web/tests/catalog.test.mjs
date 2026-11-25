import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, access } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { dirname, resolve, sep } from 'node:path';
import { filterParts, parseRoute } from '../catalog.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const catalog = JSON.parse(await readFile(resolve(root, 'generated/catalog.json'), 'utf8'));

test('native model inventory and all geometry assets stay in sync', async () => {
  const source = JSON.parse(await readFile(resolve(root, '../data/components.json'), 'utf8'));
  const assembly = JSON.parse(await readFile(resolve(root, '../data/assemblies/ASM-001.json'), 'utf8'));
  const advanced = JSON.parse(await readFile(resolve(root, '../data/advanced-components.json'), 'utf8'));
  const complex = JSON.parse(await readFile(resolve(root, '../data/complex-components.json'), 'utf8'));
  const historic = JSON.parse(await readFile(resolve(root, '../data/historic-components.json'), 'utf8'));
  source.push(...advanced, ...complex, ...historic);
  const ids = [...source.map(part => part.id), ...Object.keys(assembly.special_components)].sort();
  assert.deepEqual(catalog.parts.map(part => part.id).sort(), ids);
  for (const model of [...catalog.parts, ...catalog.assemblies.flatMap(a => a.instances)]) {
    const mesh = JSON.parse(await readFile(resolve(root, model.mesh), 'utf8'));
    assert.equal(mesh.positions.length % 3, 0);
    assert.equal(mesh.indices.length % 3, 0);
    assert.ok(mesh.positions.every(Number.isFinite));
    assert.ok(mesh.indices.length > 0 && mesh.indices.every(i => Number.isInteger(i) && i >= 0 && i < mesh.positions.length / 3));
    if (model.bounds) {
      const dimensions = [0, 1, 2].map(axis => {
        const coordinates = mesh.positions.filter((_, index) => index % 3 === axis);
        return Math.max(...coordinates) - Math.min(...coordinates);
      });
      dimensions.forEach((size, index) => assert.ok(Math.abs(size - model.bounds[index]) < .0002));
    }
  }
});

test('downloaded FCStd copies match the authoritative model payloads', async () => {
  for (const part of catalog.parts) {
    const copy = await readFile(resolve(root, part.downloads.FCStd));
    const original = await readFile(resolve(root, `../models/${part.id}/${part.id}.FCStd`));
    assert.deepEqual(copy, original);
    assert.equal(createHash('sha256').update(copy).digest('hex'), part.sourceSha256);
  }
});

test('all downloads, thumbnails, reference scans and notes resolve locally', async () => {
  const paths = [];
  for (const model of [...catalog.parts, ...catalog.assemblies]) paths.push(model.thumbnail, model.preview, model.notes, ...Object.values(model.downloads));
  for (const file of [...catalog.docs, ...catalog.scans]) paths.push(file.url);
  for (const path of paths) {
    const target = resolve(root, path);
    assert.ok(target.startsWith(root + sep));
    await access(target);
  }
});

test('search accepts traditional component spellings and combines filters', () => {
  assert.equal(filterParts(catalog.parts, { query: '散斗' })[0].id, 'DOU-001');
  assert.equal(filterParts(catalog.parts, { query: 'GONG-001 华拱', kind: 'gong' })[0].id, 'GONG-001');
  assert.equal(filterParts(catalog.parts, { query: 'SP-001', asset: '标准构件' }).length, 0);
  assert.equal(filterParts(catalog.parts, { asset: '标准构件' }).length, 68);
  assert.equal(filterParts(catalog.parts, { kind: 'reference' }).length, 3);
  assert.equal(filterParts(catalog.parts, { query: 'not-a-model' }).length, 0);
});

test('assembly instances refer to known parts and contain CAD-derived explode offsets', () => {
  for (const assembly of catalog.assemblies) {
    assert.equal(assembly.instances.length, assembly.bom.reduce((n, item) => n + item.quantity, 0));
    for (const instance of assembly.instances) {
      assert.ok(catalog.parts.some(part => part.id === instance.part));
      assert.equal(instance.explodeOffset.length, 3);
      assert.ok(instance.explodeOffset.every(Number.isFinite));
      if (instance.layer === 0) assert.deepEqual(instance.explodeOffset, [0, 0, 0]);
      else assert.ok(instance.explodeOffset[2] > 0);
    }
  }
});

test('model routes work as direct bookmarks', () => {
  assert.deepEqual(parseRoute('#/assemblies/ASM-001'), { section: 'assemblies', id: 'ASM-001' });
  assert.deepEqual(parseRoute('#/parts/DOU-004'), { section: 'parts', id: 'DOU-004' });
  assert.equal(parseRoute('#/unknown').section, 'parts');
});

test('advanced models retain their own source, tradition and dimensional units', () => {
  const measured = catalog.parts.find(p => p.id === 'FG-001');
  assert.equal(measured.assetClass, '专用模型');
  assert.deepEqual(measured.bounds, [101.5, 10, 21]);
  assert.ok(measured.sourceReferences[0].url.includes('u5b23645d4749d.pdf'));
  assert.equal(measured.parameters.find(p => p.key === 'OutputScale').unit, '倍');
  assert.ok(!measured.parameters.some(p => p.key === 'MmPerFen'));
  assert.deepEqual(filterParts(catalog.parts, { tradition: measured.tradition }).map(p => p.id), ['FG-001']);
  assert.equal(filterParts(catalog.parts, { query: '奉国寺', kind: 'accessory' })[0].id, 'FG-001');
  assert.equal(filterParts(catalog.parts.filter(p => !p.tradition.includes('实物研究')), { kind: 'ang' }).length, 8);
  assert.equal(filterParts(catalog.parts.filter(p => !p.tradition.includes('实物研究')), { kind: 'accessory' }).length, 15);
  for (const part of catalog.parts) assert.ok(part.sourceReferences.length && part.scaleNote && part.geometryScope);
});

test('upper-ang local assembly has its own sources, five support layers and special parts', () => {
  const node = catalog.assemblies.find(a => a.id === 'ASM-002');
  assert.equal(node.instances.length, 5);
  assert.equal(node.bom.length, 5);
  assert.deepEqual(node.layers, ['下承交互枓', '三瓣靴楔', '节点上昂', '上承齐心枓', '横令栱']);
  assert.ok(node.sourceReferences[0].title.includes('卷三十'));
  assert.equal(node.evidence, 'EV-016 / EV-017');
  assert.ok(node.assumptions.some(text => text.includes('不是完整五铺作')));
  assert.deepEqual(node.instances.filter(i => i.assetClass === '专用模型').map(i => i.part).sort(), ['ACC-004', 'ANG-003']);
  assert.ok(node.validation.interferenceFree && node.validation.portable);
  assert.equal(catalog.assemblies.find(a => a.id === 'ASM-001').instances.length, 10);
});

test('three complex dougong expose machined geometry and printable instance bundles', () => {
  for (const [id, count, core] of [['ASM-003',54,44],['ASM-004',68,54],['ASM-005',90,74]]) {
    const model = catalog.assemblies.find(a => a.id === id);
    assert.equal(model.instances.length,count);
    assert.equal(model.coreInstanceCount,core);
    assert.equal(model.inventoryMatched,true);
    assert.ok(model.validation.interferenceFree && model.validation.portable);
    assert.ok(model.downloads.stlBundle.endsWith('-machined-STL.zip'));
    assert.ok(model.downloads.machining.endsWith('machining.json'));
    assert.ok(model.instances.every(i => i.machined));
    assert.ok(model.layers.length > 5);
  }
  assert.equal(catalog.parts.find(p => p.id === 'ANG-107A').template,true);
  assert.equal(catalog.parts.find(p => p.id === 'GONG-001').template,false);
  assert.ok(catalog.parts.find(p => p.id === 'SP-001').parameters.some(p => p.key === 'ThicknessFen' && p.unit === '材分'));
});


test('four historic cases keep millimetres, explicit gaps and unverified inventory', async () => {
  const specs = JSON.parse(await readFile(resolve(root, '../data/historic-components.json'), 'utf8'));
  assert.equal(specs.length, 53);
  for (const spec of specs) {
    const part = catalog.parts.find(p => p.id === spec.id);
    assert.equal(part.assetClass, spec.asset_class==='研究辅助对象' ? '研究辅助对象' : spec.shared_template ? '标准构件' : '专用模型');
    assert.equal(part.template, true);
    assert.ok(!part.parameters.some(p => p.unit.includes('材分')));
    assert.equal(part.parameters.find(p => p.key === 'OutputScale').value, .05);
    assert.ok(part.parameters.some(p => p.description.includes('D')));
  }
  for (const [id,count] of [['ASM-006',33],['ASM-007',23],['ASM-008',33],['ASM-009',33]]) {
    const a = catalog.assemblies.find(a => a.id === id);
    assert.equal(a.instances.length,count);
    assert.equal(a.inventoryMatched,false);
    assert.equal(a.physicalUnit,'mm');
    assert.ok(a.assumptions.some(t => t.includes('轴位')));
    assert.ok(a.validation.interferenceFree && a.validation.portable);
    assert.ok(a.researchDoc);
    await access(resolve(root,a.researchDoc));
  }
});

test('production profiles are separate CAD exports with complete assets and explicit limits', async () => {
  assert.equal(catalog.parts.length,95);
  assert.equal(catalog.assemblies.length,9);
  assert.equal(catalog.printing.researchFilesUnchanged,653);
  assert.equal(catalog.printing.calibrationCount,16);
  assert.equal(catalog.printing.calibrated,false);
  let walls=0, pending=0;
  const paths=[catalog.printing.calibrationBundle,catalog.printing.calibrationReport,catalog.printing.notes,catalog.printing.coverage,catalog.printing.profiles];
  for (const a of catalog.assemblies) {
    const p=a.production;
    assert.equal(p.defaultZero,true);
    walls+=p.summary.supported_planar_transverse_wall||0;
    pending+=p.summary.pending_native_boolean_limit||0;
    paths.push(...Object.values(p.downloads));
    assert.ok(p.profiles.some(p=>p.id==='gap020' && p.gapMm===.2));
    for (const profile of p.profiles) {
      assert.equal(profile.calibrated,false);
      assert.equal(profile.printed,false);
      assert.deepEqual(profile.instances.map(i=>i.id),a.instances.filter(i=>i.objectRole==='component_research').map(i=>i.id));
      assert.ok(profile.bounds.every(n=>Number.isFinite(n)&&n>0));
      paths.push(profile.preview,...Object.values(profile.downloads));
      for (const i of profile.instances) {
        assert.ok(i.mesh.includes('/production/'));
        assert.equal(i.explodeOffset.length,3);
        assert.ok(i.explodeOffset.every(Number.isFinite));
        const mesh=JSON.parse(await readFile(resolve(root,i.mesh),'utf8'));
        assert.ok(mesh.positions.length>0 && mesh.positions.every(Number.isFinite));
        assert.ok(mesh.indices.length>0 && mesh.indices.length%3===0);
        assert.ok(mesh.indices.every(v=>Number.isInteger(v)&&v>=0&&v<mesh.positions.length/3));
      }
    }
  }
  const status=JSON.parse(await readFile(resolve(root,'../data/status/current.json'),'utf8'));assert.equal(walls,status.interface_summary.supported_planar_transverse_wall);assert.equal(pending,status.interface_summary.pending_native_boolean_limit);
  const custom=catalog.assemblies.find(a=>a.id==='ASM-001').production.profiles.find(p=>p.id==='trial015');
  assert.equal(custom.gapMm,.15);
  for (const path of paths) { const target=resolve(root,path);assert.ok(target.startsWith(root+sep));await access(target); }
  for (const part of catalog.parts) assert.ok(Array.isArray(part.productionUses));
});

test('forty-five historic specifications share seven native families and ship complete dependency bundles', async () => {
  const registry=JSON.parse(await readFile(resolve(root,'../data/shared-templates.json'),'utf8'));
  assert.equal(registry.case_variants.length,45);
  const shared=catalog.parts.filter(p=>p.sharedTemplate);
  assert.equal(shared.length,47);
  assert.deepEqual([...new Set(shared.map(p=>p.sharedTemplate.id))].sort(),['STD-ANG-LONG','STD-DOU-CROSS','STD-DOU-LOBED','STD-GONG-FLAT','STD-GONG-RAISED','STD-HUAHEAD-FRONT','STD-TIMBER']);
  for (const part of shared) {
    assert.equal(part.assetClass,'标准构件');
    assert.equal(part.version,part.sharedTemplate.id==='STD-TIMBER'?'0.2.0':'0.3.0');
    assert.ok(part.downloads.bundle.endsWith('-FreeCAD-spec.zip'));
    await access(resolve(root,part.downloads.bundle));
    assert.ok(catalog.parts.some(p=>p.id===part.sharedTemplate.default_spec));
    if (registry.case_variants.includes(part.id)) {
      assert.equal(part.sharedTemplate.role,'建筑尺寸规格');
      assert.equal(part.parameters.find(p=>p.key==='OutputScale').value,.05);
      assert.ok(part.evidence && part.sourceReferences.length);
    }
  }
  const historic=JSON.parse(await readFile(resolve(root,'../data/historic-components.json'),'utf8'));
  assert.equal(historic.filter(p=>!p.shared_template).length,8);
  assert.ok(historic.filter(p=>!p.shared_template).every(p=>p.id.endsWith('-SHUA')||p.id.endsWith('-SUPPORT')));
  assert.ok(catalog.parts.find(p=>p.id==='BG-ROOT').sharedTemplate.evidence_scope.includes('单案例'));
  assert.ok(historic.filter(p=>!p.shared_template).every(p=>catalog.parts.find(x=>x.id===p.id).assetClass===(p.id.endsWith('-SUPPORT')?'研究辅助对象':'专用模型')));
});


test('roles separate auxiliary inventory and preserve independently selectable candidate versions', async () => {
  assert.equal(filterParts(catalog.parts,{role:'relationship_proxy'}).length,4);
  assert.equal(filterParts(catalog.parts,{role:'envelope'}).length,4);
  const candidates=catalog.parts.filter(p=>p.researchVersions);assert.equal(candidates.length,4);
  for(const p of candidates){
    assert.equal(p.researchVersions[0].grade,'D');
    for(const v of p.researchVersions){for(const path of [v.mesh,v.preview,...Object.values(v.downloads)]) await access(resolve(root,path));}
  }
  for(const a of catalog.assemblies.filter(a=>a.researchVersions)){
    assert.equal(a.auxiliaryBom.reduce((s,b)=>s+b.quantity,0),a.id==='ASM-007'?0:2);
    assert.equal(a.instances.length,a.componentBom.concat(a.auxiliaryBom).reduce((s,b)=>s+b.quantity,0));
    assert.equal(a.production.excludedInstances.length,a.id==='ASM-007'?1:3);
    for(const v of a.researchVersions){await access(resolve(root,v.downloads.bundle));assert.deepEqual(v.instances.map(i=>i.id),a.instances.map(i=>i.id));for(const i of v.instances)await access(resolve(root,i.mesh));}
  }
  assert.ok(!catalog.assemblies.some(a=>a.instances.some(i=>i.part==='DL-SUPPORT')));
});

test('seat repairs remain separate versions with source-backed downloads and review warnings', async () => {
  const repairs=JSON.parse(await readFile(resolve(root,'../reports/envelopes/candidates.json'),'utf8'));
  for(const id of ['BG-SHUA','FG-SHUA','ASM-008','ASM-009']){
    const model=[...catalog.parts,...catalog.assemblies].find(p=>p.id===id);
    assert.deepEqual(model.researchVersions.map(v=>v.id),['profile-d1','profile-d2']);
    const [old,repaired]=model.researchVersions;
    assert.equal(old.contactReviewStatus,'needs_review');assert.equal(repaired.contactReviewStatus,'preserved');
    assert.ok(old.contactWarning.includes('待核')||old.contactWarning.includes('复核'));
    assert.notEqual(old.downloads.bundle,repaired.downloads.bundle);
    assert.notEqual(old.preview,repaired.preview);
    if(model.instances)assert.deepEqual(old.instances.map(i=>i.id),repaired.instances.map(i=>i.id));
    else{
      assert.notEqual(old.mesh,repaired.mesh);
      for(const v of model.researchVersions){const r=repairs.find(r=>r.part===id&&r.id===v.id);assert.deepEqual(await readFile(resolve(root,v.downloads.FCStd)),await readFile(resolve(root,'..',r.cad)));}
    }
  }
});
