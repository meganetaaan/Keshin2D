import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {spawn} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {setTimeout as sleep} from 'node:timers/promises';

const dir=path.dirname(fileURLToPath(import.meta.url)), root=path.join(dir,"delivery");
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
 await call('Network.enable');await call('Runtime.enable');await call('Page.enable');await call('Emulation.setDeviceMetricsOverride',{width:900,height:900,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:pathToFileURL(path.join(root,'index.html')).href});
 for(let i=0;i<150;i++){if(await js("document.getElementById('status')?.textContent===''"))break;if(i===149)throw Error('Model loading timed out '+JSON.stringify(errors)+' '+await js("document.body?.innerText"));await sleep(200);}

 await js(`document.head.insertAdjacentHTML('beforeend','<style>header,aside,.heading,.caption{display:none}main,.visual{display:block;padding:0;margin:0;max-width:none}.stage{width:100vw;height:100vh;border:none;border-radius:0}.stage:before{display:none}</style>')`);
 await fs.mkdir(tmp,{recursive:true});
 const smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
 const pulse=(t,a,b,c,d)=>smooth((t-a)/(b-a))*(1-smooth((t-c)/(d-c)));
 for(let n=0;n<312;n++){
  const t=n/24, pose=Math.sin(t*1.05)*17*(1-smooth((t-3)/1.1))+12*pulse(t,9.3,10.7,10.9,12.6);
  const eye=1-Math.max(pulse(t,1.2,1.31,1.38,1.53),pulse(t,4.15,4.65,5.4,5.8),pulse(t,7.0,7.5,8.45,8.9),pulse(t,11,11.15,11.24,11.4));
  const move=1-smooth((t-2.8)/1.2), zoom=1+.60*pulse(t,2.7,4,9,10.5);
  const data={type:'kasane:set',yaw:pose,pitch:7*Math.sin(t*1.6)*move,gazeX:.65*Math.sin(t*2)*move,gazeY:.25*Math.sin(t*1.5)*move,eye,mouth:Math.abs(Math.sin(t*10))*.7*(move+pulse(t,9.4,9.8,11.2,12.1)),wind:.65*Math.sin(t*3),hair:1,glasses:t<6.2||t>10.4};
  await js("document.getElementById('avatar').style.transformOrigin='50% 39%';document.getElementById('avatar').style.transform='scale("+zoom+")';document.getElementById('avatar').contentWindow.postMessage("+JSON.stringify(data)+",'*')");
  await sleep(32);
  const shot=await call('Page.captureScreenshot',{format:'jpeg',quality:94,fromSurface:true});
  await fs.writeFile(path.join(tmp,String(n).padStart(4,'0')+'.jpg'),Buffer.from(shot.data,'base64'));
 }
 if(errors.length)throw Error(errors.join('\n'));
 await call('Browser.close').catch(()=>{});
}finally{
 socket?.close();if(browser.exitCode===null){await Promise.race([new Promise(r=>browser.once('exit',r)),sleep(1800)]);if(browser.exitCode===null)browser.kill();}
 await fs.rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:200}).catch(()=>{});
}
