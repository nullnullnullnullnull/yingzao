import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, access } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('../', import.meta.url));
const read = async path => JSON.parse(await readFile(root + path, 'utf8'));
const data = await read('generated/buildings/index.json');
const authority = await read('../data/buildings/FG.json');

test('building variants retain independent evidence and explicit gap categories', () => {
  assert.equal(data.variants.length, 2);
  for (const v of data.variants) {
    const original = authority.variants.find(a => a.id === v.id);
    assert.deepEqual(v.parameters, original.parameters);
    assert.equal(v.parameters.MidBay.value, v.id === 'FG-2007' ? 5066 : 5040);
    assert.ok(Object.values(v.parameters).every(p => p.unit && p.source && p.locator && p.grade && p.status));
    assert.ok(v.instances.every(i => i.sources.length && i.notes && i.gaps.length));
    assert.equal(v.exportValidation.actual_zip_reopened, true);
    assert.equal(v.exportValidation.printed, false);
  }
  assert.equal(data.gaps.find(g => g.id === 'G01').status, 'explicit_gap');
  assert.equal(data.gaps.find(g => g.id === 'G02').status, 'not_acquired');
  assert.ok(!data.variants.some(v => v.basis === 'BFG-2021'));
});

test('every building mesh matches its saved CAD bounds and native explosion layer', async () => {
  for (const v of data.variants) {
    const bundle = await read(`generated/buildings/${v.id}-meshes.json`);
    assert.equal(Object.keys(bundle).length, v.instances.length);
    for (const item of v.instances) {
      const m = bundle[item.id];
      assert.ok(m.positions.length > 0 && m.positions.length % 3 === 0);
      assert.ok(m.positions.every(Number.isFinite));
      assert.ok(m.indices.length > 0 && m.indices.length % 3 === 0);
      assert.ok(m.indices.every(i => Number.isInteger(i) && i >= 0 && i < m.positions.length/3));
      const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
      for(let i=0;i<m.positions.length;i++){const a=i%3;min[a]=Math.min(min[a],m.positions[i]);max[a]=Math.max(max[a],m.positions[i]);}
      [...min,...max].forEach((n,i)=>assert.ok(Math.abs(n-item.bounds[i])<.18001, `${v.id}/${item.id} bbox within tessellation deflection`));
      assert.ok(Math.abs(item.explodeOffset[0])<1e-6 && Math.abs(item.explodeOffset[1])<1e-6);
      assert.ok(Math.abs(item.explodeOffset[2]-item.layer*1500*v.parameters.OutputScale.value)<1e-4);
    }
  }
});

test('comparison pairs stable IDs and retains real source differences', () => {
  const [a,b]=data.variants;
  assert.deepEqual(a.instances.map(i=>i.id).sort(),b.instances.map(i=>i.id).sort());
  assert.equal(data.differences.stable_ids_match,true);
  assert.equal(data.differences.members.length,a.instances.length);
  assert.ok(data.differences.members.some(m=>m.changed));
});

test('building downloads are present and delivered sources have current checksums', async () => {
  for (const v of data.variants) {
    for (const path of [v.preview,...Object.values(v.downloads)]) await access(root+path);
    const source=await readFile(root+`../assemblies/buildings/${v.id}/${v.id}.FCStd`);
    assert.equal(createHash('sha256').update(source).digest('hex'),v.sourceSha256);
    const bundle=await readFile(root+v.downloads.bundle);
    assert.equal(createHash('sha256').update(bundle).digest('hex'),v.exportValidation.bundle_sha256);
    const report=await read(v.downloads.report);
    assert.equal(report.source_sha256,v.sourceSha256);
    assert.ok(report.positive_volume_primary_intersections.length>0,'unmachined intersections remain visible in evidence');
  }
});
