import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,access} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('../',import.meta.url);
const bytes=p=>readFile(new URL(p,root));
const read=async p=>JSON.parse(await bytes(p));
const hash=b=>createHash('sha256').update(b).digest('hex');
const registry=await read('generated/buildings/registry.json');
test('registry keeps three independent buildings and six source variants',async()=>{
  assert.deepEqual(registry.buildings.map(b=>b.id),['BLD-FG','BLD-ZG','BLD-DL']);
  for(const b of registry.buildings) assert.equal((await read(b.data)).variants.length,2);
});
for(const code of ['ZG','DL']){
 const data=await read(`generated/buildings/${code}-index.json`);
 const authority=await read(`../data/buildings/${code}.json`);
 test(`${code}: provenance, missing originals and per-property assumptions survive export`,()=>{
  assert.equal(data.gaps.find(g=>g.id===`${code}-G01`).status,'not_acquired');
  if(code==='ZG')assert.equal(data.gaps.find(g=>g.id==='ZG-G05').status,'explicit_gap');
  for(const v of data.variants){
   assert.deepEqual(v.parameters,authority.variants.find(a=>a.id===v.id).parameters);
   assert.equal(v.instances.length,code==='ZG'?416:329);
   assert.ok(v.instances.every(m=>m.sources.length&&m.gaps.length&&m.properties?.connection.grade==='D'));
   assert.ok(v.instances.some(m=>Object.values(m.properties.dimensions).some(p=>p.grade==='D')));
  }
  assert.equal(data.differences.stable_ids_match,true);
  assert.ok(data.differences.members.some(m=>m.reasons.includes('dimensions')));
  assert.ok(data.differences.members.some(m=>m.reasons.includes('position')));
 });
 test(`${code}: mesh bounds and explosion come from saved native models`,async()=>{
  for(const v of data.variants){
   const mesh=await read(`generated/buildings/${v.id}-meshes.json`);
   assert.equal(Object.keys(mesh).length,v.instances.length);
   for(const m of v.instances){
    const a=mesh[m.id];assert.ok(a.positions.length&&a.positions.length%3===0&&a.positions.every(Number.isFinite));
    assert.ok(a.indices.length&&a.indices.length%3===0&&a.indices.every(i=>Number.isInteger(i)&&i>=0&&i<a.positions.length/3));
    const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
    a.positions.forEach((n,i)=>{min[i%3]=Math.min(min[i%3],n);max[i%3]=Math.max(max[i%3],n)});
    [...min,...max].forEach((n,i)=>assert.ok(Math.abs(n-m.bounds[i])<.18001,`${v.id}/${m.id}`));
    assert.ok(Math.abs(m.explodeOffset[2]-m.layer*1500*v.parameters.OutputScale.value)<1e-4);
   }
  }
 });
 test(`${code}: delivered source hashes, actual ZIP reopen and unmachined state remain explicit`,async()=>{
  for(const v of data.variants){
   for(const p of [v.preview,...Object.values(v.downloads)])await access(new URL(p,root));
   assert.equal(hash(await bytes(`../assemblies/buildings/${v.id}/${v.id}.FCStd`)),v.sourceSha256);
   assert.equal(hash(await bytes(v.downloads.bundle)),v.exportValidation.bundle_sha256);
   assert.equal(v.exportValidation.actual_zip_reopened,true);
   assert.equal(v.exportValidation.step_volume_matches,true);
   const report=await read(v.downloads.report);
   assert.equal(report.source_sha256,v.sourceSha256);
   assert.equal(report.positive_volume_primary_intersections.length,code==='ZG'?136:120);
   assert.equal(v.exportValidation.printed,false);
  }
 });
}
test('292 locked shared, research and production assets remain byte-identical',async()=>{
 const base=await read('../reports/buildings/ZG-DL-baseline.json');
 assert.equal(Object.keys(base.locked_assets).length,292);
 for(const [p,h] of Object.entries(base.locked_assets))assert.equal(hash(await bytes('../'+p)),h,p);
});
