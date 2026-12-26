/* GeoLab shell 0.2. Theme, dock open/close, inline scrubbers. Labs keep their own simulation code and element ids.
   Labs read theme colours with GL.v('--stage') or GL.p(light,dark) and redraw on the 'gltheme' event. */
(function(){'use strict';
var GL=window.GL={theme:'',cache:{},v:function(n){return this.cache[n]||(this.cache[n]=getComputedStyle(document.documentElement).getPropertyValue(n).trim())},p:function(l,d){return GL.theme==='dark'?d:l}};
function host(){try{var p=window.parent;if(p&&p!==window){var t=p.document.documentElement.dataset.theme;if(t==='dark'||t==='light')return t}}catch(e){}return null}
var mq=window.matchMedia&&matchMedia('(prefers-color-scheme: dark)'),forced=null;
function pick(){return forced||host()||(mq&&mq.matches?'dark':'light')}
function apply(){var t=pick();if(t===GL.theme)return;GL.theme=t;GL.cache={};document.documentElement.dataset.theme=t;window.dispatchEvent(new Event('gltheme'))}
try{var p=window.parent;if(p&&p!==window)new MutationObserver(function(){forced=null;apply()}).observe(p.document.documentElement,{attributes:true,attributeFilter:['data-theme']})}catch(e){}
if(mq&&mq.addEventListener)mq.addEventListener('change',function(){apply()});
window.addEventListener('message',function(e){var d=e.data;if(d&&d.type==='tgeo-theme'&&(d.theme==='dark'||d.theme==='light')){forced=d.theme;apply()}});
apply();

var dock=document.querySelector('.gl-dock');
if(dock){
var grip=dock.querySelector('.gl-grip');
var setOpen=function(v){dock.classList.toggle('open',v);grip.setAttribute('aria-expanded',String(v))};
grip.setAttribute('aria-label','Controls');grip.setAttribute('aria-expanded','false');
var start=null;
grip.addEventListener('pointerdown',function(e){start={y:e.clientY};grip.setPointerCapture(e.pointerId)});
grip.addEventListener('pointerup',function(e){if(!start)return;var dy=e.clientY-start.y;
 if(dy<-24)setOpen(true);else if(dy>24)setOpen(false);else setOpen(!dock.classList.contains('open'));start=null});
grip.addEventListener('pointercancel',function(){start=null});
grip.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();setOpen(!dock.classList.contains('open'))}});
}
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
