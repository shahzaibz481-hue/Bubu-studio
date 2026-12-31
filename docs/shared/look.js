/* Movement for the studio's look (look.css): the video screens beside the sign-in, the opening of a studio, sections
   that rise into place, cards that lean towards the pointer and the phone menu. Nothing here signs anyone in. */
(function(){
"use strict";
const calm=matchMedia("(prefers-reduced-motion:reduce)").matches,$=x=>document.getElementById(x);
/* Beside the sign-in: frames of the owner's own videos as three floating screens. */
const stage=()=>{const d=document.createElement("div");d.className="stage";d.setAttribute("aria-hidden","true");d.innerHTML='<div class="world"><i class="scr s1"></i><i class="scr s2"></i><i class="scr s3"></i></div><p>New videos every morning. You decide what goes out.</p>';
  if(!calm)addEventListener("pointermove",e=>{if(e.pointerType==="mouse"&&d.offsetParent)d.firstChild.style.transform=`rotateY(${((e.clientX/innerWidth-.5)*10).toFixed(1)}deg) rotateX(${((.5-e.clientY/innerHeight)*7).toFixed(1)}deg)`},{passive:true});return d};
/* Themes. The colours are in look.css; the choice is kept on this device and used by both studios and the sign-in. */
const THEMES=[["chocolate","Chocolate","Dark"],
 ["midnight","Midnight blue","Dark"],
 ["black","Pure black","Dark"],
 ["forest","Forest","Dark"],
 ["ocean","Deep ocean","Dark"],
 ["plum","Plum","Dark"],
 ["cherry","Cherry","Dark"],
 ["graphite","Graphite and gold","Dark"],
 ["paper","Paper","Light"],
 ["latte","Latte","Light"],
 ["sky","Sky","Light"],
 ["mint","Mint","Light"],
 ["rose","Rose","Light"],
 ["lavender","Lavender","Light"],
 ["cream","Chocolate and cream","Mixed"],
 ["navy","Navy and white","Mixed"],
 ["emerald","Emerald and sand","Mixed"],
 ["berry","Berry and blush","Mixed"]];
function theme(k,keep){if(!THEMES.some(t=>t[0]===k))k="chocolate";document.documentElement.dataset.look=k;if(keep)try{localStorage.setItem("bt-look",k)}catch(e){}const m=document.querySelector("meta[name=theme-color]"),c=getComputedStyle(document.documentElement).getPropertyValue("--cb").trim();if(m&&c)m.content=c;document.querySelectorAll("#themes [data-theme-id]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.themeId===k)))}
const saved=()=>{try{return localStorage.getItem("bt-look")||"chocolate"}catch(e){return"chocolate"}};
function themes(){
  const near=$("lo")||$("themeBtn"),b=document.createElement("button");if(!near)return;b.type="button";b.className="themes-btn ico i-palette";b.id="themesBtn";b.title="Themes";b.setAttribute("aria-label","Themes");near.parentElement.prepend(b);if($("themeBtn"))$("themeBtn").before(b);
  const d=document.createElement("dialog");d.id="themes";d.setAttribute("aria-label","Themes");d.innerHTML=`<div class="hd"><h2>Themes</h2><button type="button">Done</button></div><div class="bd">${[...new Set(THEMES.map(t=>t[2]))].map(g=>`<h3>${g==="Mixed"?"Dark and light mixed":g}</h3><div class="tset">${THEMES.filter(t=>t[2]===g).map(t=>`<button type="button" data-theme-id="${t[0]}"><i data-look="${t[0]}"><u><b></b><s></s></u></i><span>${t[1]}</span></button>`).join("")}</div>`).join("")}</div>`;document.body.append(d);
  b.onclick=()=>{theme(saved());d.showModal()};d.onclick=e=>{const t=e.target.closest("[data-theme-id]");if(t)theme(t.dataset.themeId,true);else if(e.target===d||e.target.closest(".hd button"))d.close()};
  addEventListener("storage",e=>{if(e.key==="bt-look")theme(saved())});theme(saved())}
/* The menu at the bottom of a phone. It only presses the buttons of the page's own menu, so both always agree. */
const APPS={documentary:[["overview","Home",["overview","team","status"]],["pending","Review",["pending"]],["main","Videos",["main","shorts","parts","tests","approved","rejected","revision"]],["analytics","Analytics",["analytics"]],["youtube","Accounts",["youtube","tiktok","instagram","facebook"]]],
 cartoon:[["home","Home",["home"]],["approve","Approvals",["approve"]],["youtube","Accounts",["youtube","tiktok","instagram","facebook"]],["stats","Results",["stats"]],["more","More",[]]]};
function menu(){
  const doc=!!$("tb"),from=doc?$("av"):$("side"),app=doc?$("av"):null,items=doc?APPS.documentary:APPS.cartoon;if(!from)return;
  const n=document.createElement("nav");n.id="appnav";n.setAttribute("aria-label","Main menu");n.innerHTML=items.map(([g,t])=>`<button type="button" class="ico${t==="Accounts"?" i-people":""}" data-go="${g}">${t}<b></b></button>`).join("");document.body.append(n);
  const press=g=>{const b=from.querySelector(`#ac [data-go=${g}],#tb [data-go=${g}]`)||(doc?null:from.querySelector(`[data-go=${g}]`));if(b)b.click()},sheet=on=>document.body.classList.toggle("sheet",on);let last="youtube";
  n.addEventListener("click",e=>{const b=e.target.closest("[data-go]");if(!b)return;e.stopPropagation();if(b.dataset.go==="more")return sheet(!document.body.classList.contains("sheet"));sheet(false);press(b.dataset.go==="youtube"?last:b.dataset.go);requestAnimationFrame(()=>enter(area()))});
  if(!doc){for(const b of from.querySelectorAll("[data-go]"))if(APPS.cartoon[2][2].includes(b.dataset.go))b.classList.add("acc4");document.addEventListener("click",e=>{if(document.body.classList.contains("sheet")&&!n.contains(e.target))sheet(false)});document.addEventListener("keydown",e=>{if(e.key==="Escape")sheet(false)})}
  const sync=()=>{const c=from.querySelector("#tb [aria-selected=true],#ac [aria-current],.side>[aria-current]")||from.querySelector("[aria-current=page]"),go=c&&c.dataset.go,it=items.find(x=>x[2].includes(go))||(doc?items[0]:items[4]);
    if(items.some(x=>x[1]==="Accounts"&&x[2].includes(go)))last=go;document.body.dataset.view=it[1].toLowerCase();document.body.classList.toggle("signed",doc?!app.hidden:document.documentElement.classList.contains("authok"));
    const wait=doc?(($("tb").querySelector("[data-go=pending] b")||{}).textContent||""):($("bdgHome")&&!$("bdgHome").hidden?"!":"");
    n.querySelectorAll("button").forEach((b,k)=>{if(items[k]===it)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");const t=k===(doc?1:0)&&wait!=="0"?wait:"",x=b.querySelector("b");if(x.textContent!==t)x.textContent=t})};
  const w=new MutationObserver(sync),o={attributes:true,subtree:true,attributeFilter:["aria-current","aria-selected","hidden"],childList:true};if(doc){w.observe($("tb").parentElement,o);w.observe(app,{attributes:true,attributeFilter:["hidden"]})}else{w.observe(from,o);w.observe(document.documentElement,{attributes:true,attributeFilter:["class"]})}sync()}
/* A studio opens: its card grows until it is the whole screen. */
function open(card,name,then){
  if(calm)return then(()=>{});
  const r=card.getBoundingClientRect(),o=document.createElement("div");o.className="opener";const n=document.createElement("div");n.className="opener opener-name";n.style.background="none";n.style.boxShadow="none";n.textContent=name;Object.assign(o.style,{left:r.left+"px",top:r.top+"px",width:r.width+"px",height:r.height+"px"});document.body.append(o,n);n.animate([{opacity:0,transform:"translateY(30px)"},{opacity:0,transform:"translateY(30px)",offset:.35},{opacity:1,transform:"none"}],{duration:560,easing:"ease-out",fill:"both"});
  const sx=innerWidth/r.width,sy=innerHeight/r.height,x=innerWidth/2-r.left-r.width/2,y=innerHeight/2-r.top-r.height/2,s=Math.max(sx,sy)*1.08;
  o.animate([{transform:"perspective(1200px)"},{transform:`perspective(1200px) translate(${x*.5}px,${y*.5}px) rotateY(-28deg) scale(1.12)`,offset:.4},{transform:`perspective(1200px) translate(${x}px,${y}px) scale(${s})`,borderRadius:"0"}],{duration:620,easing:"cubic-bezier(.5,0,.2,1)",fill:"forwards"}).finished.then(()=>setTimeout(()=>then(()=>{for(const x of[o,n])x.animate([{opacity:1},{opacity:0}],{duration:320,fill:"forwards"}).finished.then(()=>x.remove())}),180));}
function enter(box){if(!box||calm)return;box.classList.remove("enter");void box.offsetWidth;box.classList.add("enter");clearTimeout(enter.t);enter.t=setTimeout(()=>box.classList.remove("enter"),1000)}
const area=()=>$("pn")||document.querySelector(".bento");
window.StudioLook={open,theme,THEMES,enter:()=>enter(area())};
function ready(){
  for(const id of["gate","lv"])if($(id))$(id).prepend(stage());
  const eye=$("gS"),pw=$("gP");if(eye&&pw){const f=document.createElement("div"),b=document.createElement("button");f.className="field";pw.before(f);f.append(pw,b);b.type="button";b.className="peek ico i-eye";b.setAttribute("aria-label","Show password");b.setAttribute("aria-pressed","false");b.onclick=()=>{eye.click();b.setAttribute("aria-pressed",String(eye.checked))}}
  menu();themes();
  for(const[err,box]of[["gErr","gateF"],["le",null]]){const e=$(err);if(e)new MutationObserver(()=>{const b=box?$(box):e.closest(".box");if(e.textContent&&b){b.classList.remove("shake");void b.offsetWidth;b.classList.add("shake")}}).observe(e,{childList:true})}
  document.addEventListener("click",e=>{if(e.target.closest("[data-go]"))requestAnimationFrame(()=>enter(area()))});
  if(!calm&&matchMedia("(hover:hover) and (pointer:fine)").matches){let on=null;const kind=".nums button,.lean,.kpi,.dbox,.ttgrid a,.linkg a,.door";
    document.addEventListener("pointermove",e=>{const c=e.target.closest&&e.target.closest(kind);if(on&&on!==c){on.style.transform="";on=null}if(!c)return;on=c;c.classList.add("tilt");const r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;c.style.transform=`perspective(700px) rotateX(${(-y*7).toFixed(1)}deg) rotateY(${(x*8).toFixed(1)}deg) translateZ(6px)`},{passive:true})}
  let came=false;try{came=sessionStorage.getItem("bt-opening")==="1";sessionStorage.removeItem("bt-opening")}catch(e){}
  if(came&&!calm&&$("pn")){const o=document.createElement("div");o.className="opener";o.style.cssText="inset:0;border-radius:0";document.body.append(o);o.animate([{opacity:1},{opacity:0}],{duration:420,delay:80,fill:"both"}).finished.then(()=>o.remove());setTimeout(()=>enter(area()),120)}}
document.readyState==="loading"?document.addEventListener("DOMContentLoaded",ready):ready();
})();
