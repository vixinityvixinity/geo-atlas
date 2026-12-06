function spring(value, velocity, target, dt, omega) {
  const error = value - target, b = velocity + omega * error, decay = Math.exp(-omega * dt);
  return [target + (error + b * dt) * decay, (velocity - omega * b * dt) * decay];
}
function sample(list, x, y, t) {
  list.push({x,y,t});
  if (list.length > 10) list.shift();
}
function velocity(list, t) {
  const last = list[list.length-1];
  const first = list.find(p => last.t-p.t <= 95);
  const d = last.t-first.t;
  return d >= 5 && t-last.t < 75 ? {x:(last.x-first.x)*1000/d, y:(last.y-first.y)*1000/d} : {x:0,y:0};
}
function sheetDistance() { return Math.max(0, inspector.offsetHeight-sheetToggle.offsetHeight-1); }
function renderSheet() {
  inspector.style.transform = mobile.matches ? 'translateY(' + sheet.y + 'px)' : '';
  inspector.classList.toggle('closed', !sheet.open && !sheet.frame && !sheet.grab);
  if (mobile.matches && !sheet.frame && !sheet.grab) invalidate();
}
function moveSheet(now) {
  const dt = sheet.time ? Math.min(.05, (now-sheet.time)/1000) : 1/60;
  sheet.time = now;
  [sheet.y, sheet.vy] = spring(sheet.y, sheet.vy, sheet.target, dt, 19);
  if (Math.abs(sheet.y-sheet.target) < .25 && Math.abs(sheet.vy) < 4) {
    sheet.y = sheet.target;
    sheet.frame = sheet.time = sheet.vy = 0;
  } else sheet.frame = requestAnimationFrame(moveSheet);
  renderSheet();
}
function setSheet(open, immediate = false) {
  const closing = mobile.matches && !open;
  if (closing && panel.contains(document.activeElement)) sheetToggle.focus({preventScroll:true});
  sheet.open = open;
  sheetToggle.setAttribute('aria-expanded', open);
  panel.inert = closing;
  panel.setAttribute('aria-hidden', String(closing));
  sheet.target = open ? 0 : sheetDistance();
  if (!mobile.matches || immediate || reduced.matches) {
    cancelAnimationFrame(sheet.frame);
    sheet.y = sheet.target;
    sheet.frame = sheet.time = sheet.vy = 0;
    renderSheet();
  } else if (!sheet.frame) {
    sheet.frame = requestAnimationFrame(moveSheet);
  }
}
function resizeSheet() {
  const viewport = window.visualViewport;
  const keyboard = mobile.matches && viewport ?
    Math.max(0, workspace.getBoundingClientRect().bottom - viewport.height - viewport.offsetTop) : 0;
  workspace.style.setProperty('--surface-bottom', keyboard + 'px');
  if (!sheet.grab) setSheet(sheet.open, !sheet.frame);
}
function soften(offset, size) {
  return offset*size*.43/(size+.43*Math.abs(offset));
}
sheetToggle.addEventListener('pointerdown', e => {
  if (!mobile.matches || e.button !== 0 || sheet.grab) return;
  cancelAnimationFrame(sheet.frame);
  sheet.frame = sheet.time = 0;
  sheet.grab = {id:e.pointerId, start:e.clientY, origin:sheet.y, samples:[], moved:false};
  sample(sheet.grab.samples, 0, e.clientY, e.timeStamp);
  sheetToggle.setPointerCapture(e.pointerId);
});
sheetToggle.addEventListener('pointermove', e => {
  const g = sheet.grab;
  if (!g || g.id !== e.pointerId) return;
  const delta = e.clientY-g.start;
  if (!g.moved && Math.abs(delta) < 6) return;
  g.moved = true;
  sample(g.samples, 0, e.clientY, e.timeStamp);
  const travel = sheetDistance(), raw = g.origin+delta, hard = clamp(raw,0,travel);
  sheet.y = hard + soften(raw-hard, 85);
  renderSheet();
});
let suppressSheetClick = false;
function releaseSheet(e) {
  const g = sheet.grab;
  if (!g || g.id !== e.pointerId) return;
  sheet.grab = null;
  const cancelled = e.type !== 'pointerup';
  if (g.moved && !cancelled) {
    const speed = clamp(velocity(g.samples, e.timeStamp).y,-1500,1500);
    sheet.vy = speed;
    setSheet(sheet.y + speed*.17 < sheetDistance()/2);
    suppressSheetClick = true;
    setTimeout(() => { suppressSheetClick = false; }, 0);
  } else setSheet(sheet.open);
}
for (const event of ['pointerup','pointercancel','lostpointercapture']) sheetToggle.addEventListener(event, releaseSheet);
sheetToggle.onclick = () => { if (!suppressSheetClick) setSheet(!sheet.open); };

install(original);
resize();
new ResizeObserver(resize).observe(canvas);

function followAtlasLink() {
  const id = location.hash.slice(1);
  if (concepts.has(id) || aliases.has(id)) locate(id);
}
window.addEventListener('hashchange',followAtlasLink);
followAtlasLink();
