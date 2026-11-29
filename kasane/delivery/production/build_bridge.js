const controls = {
  yaw: ['yaw'], pitch: ['pitch'], gazeX: ['gazeX'], gazeY: ['gazeY'],
  eye: ['eyeL', 'eyeR'], mouth: ['mouthOpen']
};

addEventListener('message', event => {
  const data = event.data;
  if (event.source !== parent || !data || data.type !== 'kasane:set') return;
  if (typeof data.expression === 'string' && data.expression !== exprName &&
      (data.expression === '通常' || Object.hasOwn(model.expr || {}, data.expression))) {
    setExpr(data.expression);
  }
  for (const [key, params] of Object.entries(controls)) {
    if (!Number.isFinite(data[key])) continue;
    for (const param of params) {
      const spec = P_OF[param];
      target[param] = clamp(data[key], spec.min, spec.max);
    }
  }
  if (Number.isFinite(data.hair)) hairGain = clamp(data.hair, 0, 1);
  if (Number.isFinite(data.wind)) wind = clamp(data.wind, -1, 1);
  if (typeof data.glasses === 'boolean') byName['眼鏡'].hidden = !data.glasses;
  if (typeof data.companion === 'boolean') {
    byName['相棒の頭'].hidden = !data.companion;
    byName['相棒の台座'].hidden = !data.companion;
    byName['肩の接地影'].hidden = !data.companion;
  }
});
const fitAvatar = () => {
  VIEW.cx = MV.cx;
  VIEW.cy = MV.cy;
  VIEW.half = Math.max(1060 / MV.zoom, model.previewHalfWidth * innerHeight / Math.max(innerWidth, 1));
};
fitAvatar();
addEventListener('resize', fitAvatar);
window.__ready = true;
parent.postMessage({type: 'kasane:ready'}, '*');
