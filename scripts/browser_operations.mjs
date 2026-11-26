// Real Chrome/WebGL interaction regression. Uses an isolated temporary profile.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,rm,mkdir,readdir,stat} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const base=process.env.YINGZAO_TEST_URL||'http://127.0.0.1:4173';
const profile=await mkdtemp(resolve(tmpdir(),'yingzao-chrome-'));
const downloads=resolve(profile,'downloads');await mkdir(downloads);
const out=resolve(root,'reports/browser');await mkdir(out,{recursive:true});
const chrome=spawn(process.env.YINGZAO_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--remote-debugging-port=0',`--user-data-dir=${profile}`,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--use-angle=swiftshader','--enable-unsafe-swiftshader','about:blank'],{stdio:'ignore'});
let socket;const checks=[],errors=[],networkErrors=[],consoleErrors=[];let next=0;const pending=new Map();let session;let completedReport;
const chromeExited=new Promise(r=>chrome.once('exit',r));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const record=(name,detail={})=>{checks.push({name,...detail});console.log('BROWSER PASS',name)};
function send(method,params={},target=session){return new Promise((res,rej)=>{const id=++next;const timer=setTimeout(()=>{pending.delete(id);rej(new Error('CDP timeout '+method))},45000);pending.set(id,{res,rej,timer});socket.send(JSON.stringify({id,method,params,...(target?{sessionId:target}:{})}));})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value}
async function wait(expression,label,timeout=90000){const start=Date.now();while(Date.now()-start<timeout){if(await evaluate(expression))return;await sleep(150)}throw new Error('Waiting '+label)}
async function click(selector){const p=await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(!e)throw Error('Missing '+${JSON.stringify(selector)});e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);await send('Input.dispatchMouseEvent',{type:'mouseMoved',...p});await send('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...p});await send('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...p});await sleep(100)}
async function key(key,code=key){await send('Input.dispatchKeyEvent',{type:'keyDown',key,code});await send('Input.dispatchKeyEvent',{type:'keyUp',key,code})}
async function choose(selector,value){await click(selector);await key('Escape');await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('change',{bubbles:true}))})()`);await sleep(100)}
async function ready(id){await wait(`document.querySelector('#inspector')?.getAttribute('aria-busy')==='false' && document.querySelector('#detail-code')?.textContent.startsWith(${JSON.stringify(id)})`,'model '+id);assert(await evaluate(`!!document.querySelector('#viewer canvas') && !document.querySelector('#viewer').hidden && document.querySelector('#viewer-notice').hidden`),'WebGL fallback active')}
async function route(id,type='assemblies'){await evaluate(`location.hash=${JSON.stringify('#/'+type+'/'+id)}`);await ready(id)}
async function capture(name){await sleep(250);const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await writeFile(resolve(out,name+'.png'),Buffer.from(r.data,'base64'))}
async function hook(){await evaluate(`(async()=>{const {ModelViewer}=await import('./viewer.js');window.__qaViewers=[];for(const name of ['load','setView','setHelpersVisible','explode','setVisible']){const original=ModelViewer.prototype[name];ModelViewer.prototype[name]=function(...args){if(!window.__qaViewers.includes(this))window.__qaViewers.push(this);return original.apply(this,args)}}})()`)}
const scene=`window.__qaViewers[0]`;
async function snapshot(){return evaluate(`(()=>{const v=${scene};return {renderCalls:v.renderer.info.render.calls,count:v.meshes.length,helpers:v.meshes.filter(m=>m.userData.objectRole==='relationship_proxy').map(m=>({id:m.userData.id,visible:m.visible,opacity:m.material.opacity})),meshes:v.meshes.map(m=>({id:m.userData.id,visible:m.visible,position:m.position.toArray(),vertices:m.geometry.attributes.position.count,mesh:m.userData.mesh})),webglVersion:v.renderer.getContext().getParameter(v.renderer.getContext().VERSION)}})()`)}
try{
 let port;for(let i=0;i<100;i++){try{port=(await readFile(resolve(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break}catch{if(chrome.exitCode!==null)throw Error('Chrome exited '+chrome.exitCode);await sleep(100)}}
 if(!port)throw Error('No Chrome debugging port');
 const version=await(await fetch(`http://127.0.0.1:${port}/json/version`)).json();
 socket=new WebSocket(version.webSocketDebuggerUrl);await new Promise((res,rej)=>{socket.onopen=res;socket.onerror=rej});
 socket.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.rej(new Error(JSON.stringify(m.error))):p.res(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);else if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')consoleErrors.push(m.params);else if(m.method==='Network.responseReceived'&&m.params.response.status>=400)networkErrors.push(m.params.response);};
 const target=await send('Target.createTarget',{url:'about:blank'},null);session=(await send('Target.attachToTarget',{targetId:target.targetId,flatten:true},null)).sessionId;
 await send('Page.enable');await send('Runtime.enable');await send('Network.enable');
 await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloads,eventsEnabled:true},null);
 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
 await send('Page.navigate',{url:base+'/index.html#/parts'});await ready('DOU-004');await hook();
 await choose('#role-filter','envelope');assert.equal(await evaluate(`document.querySelectorAll('[data-model]').length`),4);record('role filter: four envelopes');
 await choose('#role-filter','relationship_proxy');assert.equal(await evaluate(`document.querySelectorAll('[data-model]').length`),4);record('role filter: four proxies');await choose('#role-filter','all');
 await click('[data-nav="assemblies"]');await ready('ASM-001');
 for(let n=1;n<=9;n++){const id='ASM-'+String(n).padStart(3,'0');await click(`[data-model="${id}"]`);await ready(id);const s=await snapshot();assert(s.count>0&&s.renderCalls>0&&s.meshes.every(m=>m.vertices>0));record('WebGL assembly '+id,{meshes:s.count,webgl:s.webglVersion});}
 await route('ASM-006');await click('[data-tab="primary"]');let s=await snapshot();assert.equal(s.count,33);assert.equal(s.helpers.length,2);assert(s.helpers.every(m=>!m.visible));
 await click('[data-helpers]');s=await snapshot();assert(s.helpers.every(m=>m.visible&&m.opacity<1));record('auxiliary visibility changes actual meshes');
 await click('#show-all');s=await snapshot();assert(s.helpers.every(m=>m.visible));await click('[data-helpers]');await click('#show-all');assert((await snapshot()).helpers.every(m=>!m.visible));record('show-all respects helper switch');
 for(const n of [6,7,8,9]){const id='ASM-'+String(n).padStart(3,'0');await route(id);await click('[data-tab="primary"]');for(const v of ['profile-d1','profile-d2','baseline']){await click(`[data-research-variant="${v}"]`);await ready(id);assert.equal(await evaluate(`document.querySelector('[data-research-variant="${v}"]').getAttribute('aria-pressed')`),'true');const loaded=await snapshot();assert.equal(loaded.count,n===7?23:33);if(v==='profile-d2')assert(loaded.meshes.every(m=>m.mesh.includes(id+'-profile-d2/')));if(v==='profile-d1')assert(loaded.meshes.every(m=>m.mesh.includes('/candidates/'+id+'/'))); }record('baseline/D1/D2 '+id);}
 await route('ASM-006');await click('[data-tab="production"]');await click('[data-print-variant="gap020"]');await ready('ASM-006');s=await snapshot();assert.equal(s.count,30);assert.equal(s.helpers.length,0);assert(s.meshes.every(m=>m.id!=='Shua'));record('production excludes envelope/proxies',{meshes:s.count});
 for(const [id,joint,count] of [['ASM-006','J0087',9],['ASM-008','J0095',10],['ASM-009','J0075',1]]){await route(id);await click('[data-tab="production"]');await click('[data-print-variant="gap020"]');await ready(id);await click('#detail-content details.parameter-note summary');const table=await evaluate(`document.querySelector('#detail-content details.parameter-note').textContent`);assert(table.includes(joint));assert.equal(await evaluate(`document.querySelectorAll('#detail-content details.parameter-note tbody tr').length`),count);if(id!=='ASM-009')assert(table.includes('原自动分配：HuaHead')&&table.includes('Ang1'));record('regional machining table '+id,{regions:count});}
 await route('ASM-006');
 await click('[data-tab="primary"]');const before=await snapshot();await click('#explode');await key('End');await wait(`document.querySelector('#explode').value==='100'`,'explosion slider');const after=await snapshot();assert(after.meshes.some((m,i)=>m.position[2]!==before.meshes[i].position[2]));record('explosion moves actual meshes');
 await click('[data-visible="Ang1"]');assert.equal((await snapshot()).meshes.find(m=>m.id==='Ang1').visible,false);await click('#show-all');assert.equal((await snapshot()).meshes.find(m=>m.id==='Ang1').visible,true);record('BOM visibility and show-all');
 await click('[data-instance="Ang1"]');assert(await evaluate(`!document.querySelector('#selected-instance').hidden`));await click('[data-open-part="ZG-ANG1"]');await ready('ZG-ANG1');record('instance opens linked source component');
 await route('ASM-001');await click('[data-tab="production"]');await click('[data-print-variant="trial015"]');await ready('ASM-001');assert(await evaluate(`document.querySelector('#detail-content').textContent.includes('0.15')`));record('named trial015 loads');
 const link='a[download][href$="-production-FreeCAD.zip"]';
 const href=await evaluate(`document.querySelector(${JSON.stringify(link)})?.getAttribute('href')`);if(href){await click(link);await wait(`true`,'download start');let found;for(let i=0;i<300;i++){const f=(await readdir(downloads)).find(n=>n.endsWith('.zip'));if(f){found=f;break}await sleep(100)}assert(found,'actual ZIP download not completed');assert((await stat(resolve(downloads,found))).size>0);const downloaded=await readFile(resolve(downloads,found));assert.equal(createHash('sha256').update(downloaded).digest('hex'),createHash('sha256').update(await readFile(resolve(root,'web',href))).digest('hex'));record('actual browser ZIP download',{file:found,bytes:(await stat(resolve(downloads,found))).size});}else throw Error('Production download link missing');
 await route('ASM-006');await click('[data-tab="primary"]');await evaluate("document.querySelector('#viewer').scrollIntoView({block:'center'})");await capture('desktop');
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await sleep(300);assert(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'narrow layout overflows');await click('[data-research-variant="profile-d2"]');await ready('ASM-006');await capture('narrow');record('390px candidate interaction without page overflow');
 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
 await send('Page.navigate',{url:base+'/buildings.html'});await wait(`document.querySelector('#building-content') && !document.querySelector('#building-content').hidden`,'building load');await hook();await click('[data-building-view="top"]');await wait(`window.__qaViewers.length>0 && document.querySelector('#left-view canvas')`,'building WebGL');assert(await evaluate(`document.querySelector('#left-fallback').hidden`));
 await click('#section');assert(await evaluate(`window.__qaViewers[0].meshes.every(m=>m.material.clippingPlanes?.length===1)`));record('building clipping actual materials');
 await click('#compare');await wait(`!document.querySelector('#right-panel').hidden && document.querySelector('#right-view canvas')`,'comparison');await wait(`window.__qaViewers.length===2 && window.__qaViewers[1].meshes.length===1175`,'comparison meshes');record('two building versions WebGL',{members:1175});
 await choose('#highlight','difference');await choose('#variant','FG-2007');await wait(`window.__qaViewers[0].meshes.length===1175 && window.__qaViewers[0].meshes.every(m=>m.userData.mesh.includes('FG-2007-meshes')) && window.__qaViewers[1].meshes.length===1175 && window.__qaViewers[1].meshes.every(m=>m.userData.mesh.includes('FG-TALK-meshes'))`,'actual version meshes');assert(await evaluate(`window.__qaViewers[0].meshes.some(m=>m.material.color.getHexString()==='9771ad')`),'difference highlight missing');await capture('building');record('building version switch and difference highlight');
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await sleep(300);assert(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'narrow building overflow');await click('#section');assert(await evaluate(`window.__qaViewers[0].meshes.every(m=>m.material.clippingPlanes.length===0)`));await capture('building-narrow');record('390px building clipping controls');
 assert.equal(consoleErrors.length,0,JSON.stringify(consoleErrors));assert.equal(errors.length,0,JSON.stringify(errors));assert.equal(networkErrors.length,0,JSON.stringify(networkErrors));
 await rm(resolve(out,'failure.json'),{force:true});
 completedReport={issue:'16',status:'verified',browser:version.Browser,renderer:'SwiftShader, actual WebGL',isolated_profile:true,checks,uncaught_exceptions:errors,console_errors:consoleErrors,http_errors:networkErrors,physical_printing_verified:false};
}catch(e){await writeFile(resolve(out,'failure.json'),JSON.stringify({error:String(e.stack),checks,errors,networkErrors},null,2));throw e}
finally{
 if(socket?.readyState===WebSocket.OPEN){try{await send('Browser.close',{},null)}catch{}}
 socket?.close();if(chrome.exitCode===null)chrome.kill();
 await Promise.race([chromeExited,sleep(5000)]);
 await rm(profile,{recursive:true,force:true,maxRetries:20,retryDelay:200});
}
if(completedReport){
 completedReport.source_sha256={};
 for(const file of ['scripts/browser_operations.mjs','web/app.js','web/viewer.js','web/buildings.js','web/index.html','web/buildings.html','web/styles.css','web/buildings.css'])completedReport.source_sha256[file]=createHash('sha256').update(await readFile(resolve(root,file))).digest('hex');
 completedReport.temporary_profile_removed=true;
 await writeFile(resolve(root,'reports/issues/16.json'),JSON.stringify(completedReport,null,2)+'\n');
 console.log('BROWSER COMPLETE',checks.length,'checks; temporary profile removed');
}
