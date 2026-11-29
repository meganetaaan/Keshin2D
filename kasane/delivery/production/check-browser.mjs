import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';

const dir=path.dirname(fileURLToPath(import.meta.url)), root=path.dirname(dir);
const executable=process.env.AVATAR_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const profile=await fs.mkdtemp(path.join(os.tmpdir(),'kasane-qa-'));
const browser=spawn(executable,['--headless','--remote-debugging-port=0','--user-data-dir='+profile,'--disable-background-networking','--no-first-run','--disable-component-update','--disable-sync','--disable-dev-shm-usage','--disk-cache-size=1048576','--disable-gpu-shader-disk-cache','--window-size=1220,880',...(process.env.KASANE_SOFTWARE_GL?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]),'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
const tmp=process.env.KASANE_FRAMES || path.resolve('kasane-browser-frames');
let socket;
try{
 const url=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('No DevTools endpoint')),20000);
  browser.stderr.on('data',buf=>{const m=String(buf).match(/DevTools listening on (ws:\/\/[^\s]+)/);if(m){clearTimeout(timer);resolve(m[1]);}});
  browser.once('exit',code=>{clearTimeout(timer);reject(Error('Browser exited '+code));});
 });
 const page=(await (await fetch('http://'+new URL(url).host+'/json/list')).json()).find(t=>t.type==='page');
 socket=new WebSocket(page.webSocketDebuggerUrl);
 await new Promise(r=>socket.addEventListener('open',r,{once:true}));
 const pending=new Map(), errors=[], external=[];
 let id=0;
 socket.onmessage=e=>{
  const msg=JSON.parse(e.data);
  if(msg.id){const cb=pending.get(msg.id);pending.delete(msg.id);if(msg.error)cb.reject(Error(msg.error.message));else cb.resolve(msg.result);}
  if(msg.method==='Network.requestWillBeSent' && /^https?:/.test(msg.params.request.url))external.push(msg.params.request.url);
  if(msg.method==='Runtime.exceptionThrown')errors.push(msg.params.exceptionDetails.exception?.description||msg.params.exceptionDetails.text);
 };
 const call=(method,params={})=>new Promise((resolve,reject)=>{pending.set(++id,{resolve,reject});socket.send(JSON.stringify({id,method,params}));});
 const js=async expression=>{const res=await call('Runtime.evaluate',{expression,returnByValue:true});if(res.exceptionDetails)throw Error(res.exceptionDetails.exception?.description||res.exceptionDetails.text);return res.result.value;};
 await call('Network.enable');await call('Runtime.enable');await call('Page.enable');await call('Emulation.setDeviceMetricsOverride',{width:1220,height:880,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(path.join(root,'index.html')).href});
 for(let i=0;i<150;i++){if(await js("document.getElementById('status')?.textContent===''"))break;if(i===149)throw Error('Model loading timed out '+JSON.stringify(errors)+' '+await js("document.body?.innerText"));await sleep(200);}
 const clip=await js("(()=>{const r=document.querySelector('#stage').getBoundingClientRect();return {x:r.x+2,y:r.y+2,width:r.width-4,height:r.height-4,scale:1}})()");
 const shot=async(name,area=clip)=>{const {data}=await call('Page.captureScreenshot',{format:'jpeg',quality:87,captureBeyondViewport:false,...(area?{clip:area}:{})});await fs.writeFile(path.join(tmp,name+'.jpg'),Buffer.from(data,'base64'));};
 const click=async id=>{const r=await js("(()=>{const b=document.getElementById("+JSON.stringify(id)+").getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2}})()");await call('Input.dispatchMouseEvent',{type:'mousePressed',...r,button:'left',clickCount:1});await call('Input.dispatchMouseEvent',{type:'mouseReleased',...r,button:'left',clickCount:1});};
 const range=async (id,value)=>{await js("document.getElementById('"+id+"').focus()");const key=value==='min'?'Home':value==='max'?'End':null;
 if(key){for(const type of ['keyDown','keyUp'])await call('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:key==='Home'?36:35});}
 else await js("document.getElementById('"+id+"').value="+Number(value)+";document.getElementById('"+id+"').dispatchEvent(new Event('input',{bubbles:true}))");};
 await fs.mkdir(tmp,{recursive:true});
 await sleep(600);await shot('front');await shot('studio',null);
 await click('companion');await sleep(250);await shot('shoulder-off');
 if(await js("document.getElementById('companion').checked"))throw Error('Companion toggle failed');
 await click('companion');await sleep(250);await shot('shoulder-on');
 const start={x:Math.floor(clip.x+clip.width/2),y:Math.floor(clip.y+clip.height/2)};
 await call('Input.dispatchMouseEvent',{type:'mousePressed',...start,button:'left',clickCount:1});
 await call('Input.dispatchMouseEvent',{type:'mouseMoved',x:start.x+65,y:start.y-45,button:'left',buttons:1});
 await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:start.x+65,y:start.y-45,button:'left',clickCount:1});
 if(!await js("Number(document.getElementById('yaw').value)>0 && Number(document.getElementById('pitch').value)>0")) throw Error('drag failed');
 await click('reset');
 for(const [name,y,p] of [['left','min',0],['right','max',0],['up',0,'max'],['down',0,'min'],['leftUp','min','max'],['rightUp','max','max'],['leftDown','min','min'],['rightDown','max','min']]){
   await range('yaw',y);await range('pitch',p);await sleep(340);await shot(name);
 }
 await click('reset');await click('glasses');await sleep(400);await shot('bare');
 for(const [name,id,val] of [['gazeLeft','gazeX','min'],['gazeRight','gazeX','max'],['gazeUp','gazeY','max'],['gazeDown','gazeY','min'],['half','eye',.5],['nearClosed','eye',.1],['closed','eye','min'],['openMouth','mouth','max']]){
  await range(id,val);await sleep(350);await shot(name);await range(id,id==='eye'?1:0);
 }
 await range('eye','min');await click('glasses');await sleep(350);await shot('closedGlasses');await click('glasses');await range('eye',1);await sleep(350);
 await click('blink');await sleep(105);await shot('blink');await sleep(400);
 await click('talk');await sleep(320);await shot('talk');await click('talk');
 await click('wind');await sleep(170);await shot('wind');await sleep(1900);
 await click('reset');await click('demo');
 const started=Date.now();const timings=[];
 for(let i=0;i<72;i++){await sleep(Math.max(0,started+i*100-Date.now()));timings.push(Date.now()-started);await shot('frame'+String(i).padStart(2,'0'));}
 await click('demo');await js("document.getElementById('pointer').focus()");
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowRight',code:'ArrowRight',windowsVirtualKeyCode:39});await sleep(350);
 if(await js("document.getElementById('yaw').value")!=='2')throw Error('arrow control failed');
 await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await sleep(250);
 if(await js('document.documentElement.scrollWidth>innerWidth'))throw Error('mobile overflow');
 await shot('mobile',null);
 await call('Emulation.setDeviceMetricsOverride',{width:1000,height:1000,deviceScaleFactor:1,mobile:false});
 await call('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
 await js("document.head.insertAdjacentHTML('beforeend','<style>:root,body,.stage{background:transparent!important}:root{overflow:hidden}.stage:before,header,.heading,.caption,#status{display:none}aside{position:absolute;top:100vh}main{display:block;padding:0}.stage{height:100vh;width:100vw;border:none;border-radius:0}</style>')");
 await js("document.getElementById('reset').click()");
 const expressions=['neutral','smile','surprise','worried','wink'];
 for(const [index,name] of expressions.entries()){
  await js("document.getElementById('preset-"+index+"').click()");
  await sleep(850);
  if(await js("document.getElementById('preset-"+index+"').getAttribute('aria-pressed')")!=='true')throw Error('Preset failed '+name);
  const png=await call('Page.captureScreenshot',{format:'png',clip:{x:0,y:0,width:1000,height:1000,scale:1}});
  await fs.writeFile(path.join(tmp,'expression-'+name+'.png'),Buffer.from(png.data,'base64'));
 }
 await js("document.getElementById('companion').click()");
 await sleep(250);
 const hidden=await call('Page.captureScreenshot',{format:'png',clip:{x:0,y:0,width:1000,height:1000,scale:1}});
 await fs.writeFile(path.join(tmp,'companion-wink-off.png'),Buffer.from(hidden.data,'base64'));
 await js("document.getElementById('reset').click()");
 if(await js("document.getElementById('preset-0').getAttribute('aria-pressed')")!=='true')throw Error('Expression reset failed');
 await fs.writeFile(path.join(tmp,'timings.json'),JSON.stringify(timings));
 if(external.length)throw Error('External requests '+external.join(', '));
 if(errors.length)throw Error(errors.join('\n'));console.log('Verified real file:// preview, saved '+tmp);
 await call('Browser.close').catch(()=>{});
}finally{
 socket?.close();if(browser.exitCode===null){await Promise.race([new Promise(r=>browser.once('exit',r)),sleep(1800)]);if(browser.exitCode===null)browser.kill();}
 await fs.rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200}).catch(()=>{});
}
