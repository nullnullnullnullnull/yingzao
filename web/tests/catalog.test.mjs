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
  assert.equal(filterParts(catalog.parts, { query: '华拱', kind: 'gong' })[0].id, 'GONG-001');
  assert.equal(filterParts(catalog.parts, { query: 'SP-001', asset: '标准构件' }).length, 0);
  assert.equal(filterParts(catalog.parts, { asset: '标准构件' }).length, 9);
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
