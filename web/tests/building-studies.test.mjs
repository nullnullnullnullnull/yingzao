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
   assert.equal(v.revision,'0.2.0');
   assert.ok(v.instances.length>(code==='ZG'?416:329));
   assert.ok(v.instances.some(m=>m.componentRole==='连续柱头枋'));
   assert.ok(v.instances.some(m=>m.componentRole?.includes('华栱')));
   assert.ok(v.instances.filter(m=>m.bracketId).every(m=>m.geometryRecipe && m.properties.localDimensions));
   assert.equal(v.parameters.RiseAtCorner.value,0);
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
   assert.ok(report.positive_volume_primary_intersections.length>0);
   assert.deepEqual(report.primary_floating_candidates,[]);
   assert.equal(report.logical_brackets_not_used_as_graph_nodes,true);
   assert.equal(report.seat_status_counts.gap,0);
   assert.equal(report.seat_status_counts.side_contact_only,0);
   assert.ok(report.column_head_seats.every(s=>s.horizontal_contact_area_at_output_scale_mm2>0 && s.top_datum_matches));
   assert.ok(report.continuous_fang_checks.every(r=>r.continuous));
   assert.equal(report.source_height_datum.matches,true);
   assert.ok(v.instances.filter(m=>m.layer===5).every(m=>m.stockEndLap?.grade==='D'));
   assert.ok(!v.instances.some(m=>m.id==='PURLIN_4_1'));
   if(code==='DL') assert.equal(report.source_height_datum.actual_mm,v.id==='DL-RECORD'?8570:8684);
   assert.equal(v.exportValidation.printed,false);
  }
 });
}
test('292 core assets retain their isolation baseline or recorded main production updates',async()=>{
 const base=await read('../reports/buildings/ZG-DL-baseline.json');
 const integration=await read('../reports/buildings/ZG-DL-main-integration.json');
 assert.equal(Object.keys(base.locked_assets).length,292);
 for(const [p,change] of Object.entries(integration.approvedMainOverrides)){
  assert.equal(change.previousSha256,base.locked_assets[p],p);
 }
 for(const [p,h] of Object.entries(base.locked_assets)){
  assert.equal(hash(await bytes('../'+p)),integration.approvedMainOverrides[p]?.mainSha256 || h,p);
 }
 const catalog=await read('generated/catalog.json');
 delete catalog.buildings;
 assert.equal(hash(Buffer.from(JSON.stringify(catalog))),integration.catalogNonBuildingSha256);
});

test('frozen v0.1 authoritative assets retain exact hashes and archived web sources',async()=>{
 const frozen=await read('../archives/buildings/v0.1/manifest.json');
 for(const [p,h] of Object.entries(frozen.files))assert.equal(hash(await bytes('../archives/buildings/v0.1/'+p)),h,p);
 for(const code of ['ZG','DL']){
  const old=await read(`generated/archive/v0.1/${code}-index.json`);
  assert.match(old.revisionWarning,/断开/);
  for(const v of old.variants){
   assert.equal(v.revision,'0.1.0');
   assert.equal(v.instances.length,code==='ZG'?416:329);
   assert.equal(hash(await bytes(`../archives/buildings/v0.1/assemblies/buildings/${v.id}/${v.id}.FCStd`)),v.sourceSha256);
   assert.equal(hash(await bytes(v.downloads.bundle)),v.exportValidation.bundle_sha256);
   for(const m of v.instances)assert.ok(m.mesh.startsWith('generated/archive/v0.1/'));
  }
  const entry=registry.buildings.find(b=>b.code===code);
  assert.deepEqual(entry.revisions.map(r=>r.id),['0.2.0','0.1.0']);
 }
});
