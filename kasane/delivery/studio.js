'use strict';
const byId = id => document.getElementById(id);
const defaults = {yaw:0,pitch:0,gazeX:0,gazeY:0,eye:1,mouth:0,hair:1,wind:0,glasses:true,companion:true,expression:'通常'};
const state = {...defaults};
const sliders = new Map();
let demoStart = null, talkStart = null, blinkStart = null, gustStart = null, ready = false;
const clamp = (n,min,max) => Math.min(max,Math.max(min,n));
const controls = [
  ['pose','yaw','左右',-20,20,1,'°'], ['pose','pitch','上下',-14,14,1,'°'],
  ['look','gazeX','左右',-1,1,.01,'%'], ['look','gazeY','上下',-1,1,.01,'%'],
  ['expression','eye','目の開き',0,1,.01,'%'], ['expression','mouth','口の開き',0,1,.01,'%']
];
for(const [group,id,title,min,max,step,unit] of controls){
  const row = document.createElement('div');
  row.className = 'row';
  row.innerHTML = '<div class="rowhead"><label for="'+id+'">'+title+'</label><output for="'+id+'"></output></div><input type="range" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'">';
  byId(group).append(row);
  const input = byId(id);
  sliders.set(id,{input,out:row.querySelector('output'),unit});
  input.addEventListener('input',()=>{
    stopDemo();
    if(id==='mouth') toggleTalk(false);
    if(id==='eye') blinkStart=null;
    state[id]=Number(input.value);
    paint(state);
  });
}
function paint(values){
  for(const [id,{input,out,unit}] of sliders){
    input.value = values[id];
    out.value = Math.round(values[id]*(unit==='%'?100:1))+unit;
  }
  byId('glasses').checked=values.glasses;
  byId('companion').checked=values.companion;
  for(const button of byId('presets').children){
    const selected=String(button.textContent===values.expression);
    if(button.getAttribute('aria-pressed')!==selected)button.setAttribute('aria-pressed',selected);
  }
  if(ready) byId('avatar').contentWindow.postMessage({type:'kasane:set',...values,gazeY:-values.gazeY},'*');
}
function stopDemo(){
  demoStart=null;
  byId('demo').setAttribute('aria-pressed','false');
  byId('demo').textContent='▶ デモ再生';
}
function toggleTalk(on){
  talkStart=on?performance.now():null;
  byId('talk').setAttribute('aria-pressed',String(on));
}
function reset(){
  stopDemo(); toggleTalk(false); blinkStart=null; gustStart=null;
  Object.assign(state,defaults); paint(state);
}
const expressionNames=['通常','笑顔','驚き','困り顔','ウインク'];
for(const [index,name] of expressionNames.entries()){
  const button=document.createElement('button');
  button.type='button';button.id='preset-'+index;button.textContent=name;
  button.setAttribute('aria-pressed',String(name===state.expression));
  button.onclick=()=>{stopDemo();state.expression=name;paint(state);};
  byId('presets').append(button);
}
byId('reset').onclick=reset;
byId('blink').onclick=()=>{stopDemo();blinkStart=performance.now();};
byId('wind').onclick=()=>{stopDemo();gustStart=performance.now();};
byId('talk').onclick=()=>{stopDemo();toggleTalk(talkStart===null);paint(state);};
byId('glasses').onchange=e=>{stopDemo();state.glasses=e.target.checked;paint(state);};
byId('companion').onchange=e=>{state.companion=e.target.checked;paint(state);};
byId('demo').onclick=()=>{
  if(demoStart!==null){reset();return;}
  reset();demoStart=performance.now();byId('demo').setAttribute('aria-pressed','true');byId('demo').textContent='■ デモ停止';
};
function speech(t){
  const syllables=[0,.66,.23,.90,.12,.48,0,0,.77,.31,.55,.09,.72,.26,0,0];
  const k=(t*5)%syllables.length, i=Math.floor(k), f=(1-Math.cos(Math.PI*(k-i)))/2;
  return syllables[i]*(1-f)+syllables[(i+1)%syllables.length]*f;
}
function tick(now){
  if([demoStart,talkStart,blinkStart,gustStart].some(v=>v!==null)){
    const values={...state};
    if(demoStart!==null){
      const t=(now-demoStart)/1000;
      values.yaw=17*Math.sin(t*1.05);values.pitch=11*Math.sin(t*1.65);
      values.gazeX=.8*Math.sin(t*1.9);values.gazeY=.6*Math.sin(t*1.2);
      const blink=(t+.4)%2.6;
      values.eye=blink<.27?1-Math.sin(Math.PI*blink/.27):1;
      values.mouth=speech(t);values.wind=.58*Math.sin(t*2.2);
      values.glasses=t%8<4.8;
      values.expression=expressionNames[Math.floor(t/2.5)%expressionNames.length];
    }
    if(talkStart!==null) values.mouth=speech((now-talkStart)/1000);
    if(blinkStart!==null){
      const f=(now-blinkStart)/295;
      if(f>=1) blinkStart=null;else values.eye=state.eye*(1-Math.sin(Math.PI*f));
    }
    if(gustStart!==null){
      const t=(now-gustStart)/1000;
      if(t>=2)gustStart=null;else values.wind=Math.sin(t*8)*Math.exp(-t*1.7);
    }
    paint(values);
  }
  requestAnimationFrame(tick);
}
const pad=byId('pointer');
let drag=null;
pad.onpointerdown=e=>{stopDemo();drag={x:e.clientX,y:e.clientY,yaw:state.yaw,pitch:state.pitch};pad.setPointerCapture(e.pointerId);};
pad.onpointermove=e=>{
  if(!drag)return;
  state.yaw=clamp(drag.yaw+(e.clientX-drag.x)*60/pad.clientWidth,-20,20);
  state.pitch=clamp(drag.pitch+(drag.y-e.clientY)*48/pad.clientHeight,-14,14);
  paint(state);
};
pad.onlostpointercapture=()=>{drag=null;};
pad.onkeydown=e=>{
  const delta={ArrowLeft:[-2,0],ArrowRight:[2,0],ArrowUp:[0,2],ArrowDown:[0,-2]}[e.key];
  if(!delta)return;e.preventDefault();stopDemo();
  state.yaw=clamp(state.yaw+delta[0],-20,20);state.pitch=clamp(state.pitch+delta[1],-14,14);paint(state);
};
window.addEventListener('message',e=>{
  if(e.source!==byId('avatar').contentWindow)return;
  if(e.data?.type==='kasane:ready'){ready=true;byId('status').textContent='';paint(state);}
  if(e.data?.type==='kasane:error')byId('status').textContent='読み込みに失敗しました。'+(e.data.message||'');
});
paint(state);requestAnimationFrame(tick);
