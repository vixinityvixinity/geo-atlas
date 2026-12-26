/* GeoLab shell 0.1. Dock open/close and drag, inline scrubbers. Labs keep their own simulation code and element ids. */
(function(){'use strict';
var dock=document.querySelector('.gl-dock');if(!dock)return;
var grip=dock.querySelector('.gl-grip'),root=document.querySelector('.gl');
function wide(){return root.getBoundingClientRect().width>=46*16}
function setOpen(v){dock.classList.toggle('open',v);grip.setAttribute('aria-expanded',String(v))}
grip.setAttribute('aria-label','Controls');grip.setAttribute('aria-expanded','false');
var start=null;
grip.addEventListener('pointerdown',function(e){start={x:e.clientX,y:e.clientY,l:dock.offsetLeft,t:dock.offsetTop,moved:false};grip.setPointerCapture(e.pointerId)});
grip.addEventListener('pointermove',function(e){if(!start)return;var dx=e.clientX-start.x,dy=e.clientY-start.y;
 if(Math.abs(dx)+Math.abs(dy)>6)start.moved=true;
 if(wide()&&start.moved){var r=root.getBoundingClientRect();dock.style.left=Math.max(0,Math.min(r.width-dock.offsetWidth,start.l+dx))+'px';dock.style.top=Math.max(0,Math.min(r.height-dock.offsetHeight,start.t+dy))+'px';dock.style.bottom='auto'}});
grip.addEventListener('pointerup',function(e){if(!start)return;var dy=e.clientY-start.y;
 if(!start.moved)setOpen(!dock.classList.contains('open'));
 else if(!wide()){if(dy<-24)setOpen(true);else if(dy>24)setOpen(false)}
 start=null});
grip.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();setOpen(!dock.classList.contains('open'))}});

/* Inline scrubbers: <span class="gl-scrub" data-for="inputId" data-unit=" W"></span> follows and drives a range input. */
document.querySelectorAll('.gl-scrub').forEach(function(s){
 var inp=document.getElementById(s.dataset.for);if(!inp)return;var u=s.dataset.unit||'';
 s.tabIndex=0;s.setAttribute('role','slider');s.setAttribute('aria-valuemin',inp.min);s.setAttribute('aria-valuemax',inp.max);
 function show(){s.textContent=(+inp.value).toString()+u;s.setAttribute('aria-valuenow',inp.value)}
 function set(v,commit){var st=+inp.step||1,mn=+inp.min,mx=+inp.max;v=Math.round(v/st)*st;v=Math.max(mn,Math.min(mx,+v.toFixed(4)));inp.value=v;inp.dispatchEvent(new Event('input',{bubbles:true}));if(commit)inp.dispatchEvent(new Event('change',{bubbles:true}));show()}
 var x0=null,v0=0;
 s.addEventListener('pointerdown',function(e){x0=e.clientX;v0=+inp.value;s.setPointerCapture(e.pointerId)});
 s.addEventListener('pointermove',function(e){if(x0==null)return;var span=(+inp.max-+inp.min);set(v0+(e.clientX-x0)/200*span,false)});
 s.addEventListener('pointerup',function(){if(x0!=null){x0=null;inp.dispatchEvent(new Event('change',{bubbles:true}))}});
 s.addEventListener('keydown',function(e){var st=+inp.step||1,d=e.key==='ArrowRight'||e.key==='ArrowUp'?st:e.key==='ArrowLeft'||e.key==='ArrowDown'?-st:0;if(d){e.preventDefault();set(+inp.value+d,true)}});
 inp.addEventListener('input',show);show()});
})();
