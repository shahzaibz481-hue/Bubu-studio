/* Movement for the studio's look (look.css): the chocolate bar behind the sign-in, the opening of a studio, sections
   that rise into place and cards that lean towards the pointer. Decoration only: nothing here signs anyone in. */
(function(){
"use strict";
const calm=matchMedia("(prefers-reduced-motion:reduce)").matches,$=x=>document.getElementById(x);
const bar=()=>{const d=document.createElement("div");d.className="bar3d";d.setAttribute("aria-hidden","true");for(let i=0;i<42;i++){const p=document.createElement("i");p.style.setProperty("--n",(i%7)+Math.floor(i/7));d.append(p)}return d};
/* A studio opens: its card grows until it is the whole screen. */
function open(card,name,then){
  if(calm)return then(()=>{});
  const r=card.getBoundingClientRect(),o=document.createElement("div");o.className="opener";const n=document.createElement("div");n.className="opener opener-name";n.style.background="none";n.style.boxShadow="none";n.textContent=name;Object.assign(o.style,{left:r.left+"px",top:r.top+"px",width:r.width+"px",height:r.height+"px"});document.body.append(o,n);n.animate([{opacity:0,transform:"translateY(30px)"},{opacity:0,transform:"translateY(30px)",offset:.35},{opacity:1,transform:"none"}],{duration:560,easing:"ease-out",fill:"both"});
  const sx=innerWidth/r.width,sy=innerHeight/r.height,x=innerWidth/2-r.left-r.width/2,y=innerHeight/2-r.top-r.height/2,s=Math.max(sx,sy)*1.08;
  o.animate([{transform:"perspective(1200px)"},{transform:`perspective(1200px) translate(${x*.5}px,${y*.5}px) rotateY(-28deg) scale(1.12)`,offset:.4},{transform:`perspective(1200px) translate(${x}px,${y}px) scale(${s})`,borderRadius:"0"}],{duration:620,easing:"cubic-bezier(.5,0,.2,1)",fill:"forwards"}).finished.then(()=>setTimeout(()=>then(()=>{for(const x of[o,n])x.animate([{opacity:1},{opacity:0}],{duration:320,fill:"forwards"}).finished.then(()=>x.remove())}),180));}
function enter(box){if(!box||calm)return;box.classList.remove("enter");void box.offsetWidth;box.classList.add("enter");clearTimeout(enter.t);enter.t=setTimeout(()=>box.classList.remove("enter"),1000)}
const area=()=>$("pn")||document.querySelector(".bento");
window.StudioLook={open,enter:()=>enter(area())};
function ready(){
  for(const id of["gate","studioChooser","lv"])if($(id))$(id).prepend(bar());
  for(const[err,box]of[["gErr","gateF"],["le",null]]){const e=$(err);if(e)new MutationObserver(()=>{const b=box?$(box):e.closest(".box");if(e.textContent&&b){b.classList.remove("shake");void b.offsetWidth;b.classList.add("shake")}}).observe(e,{childList:true})}
  document.addEventListener("click",e=>{if(e.target.closest("[data-go]"))requestAnimationFrame(()=>enter(area()))});
  if(!calm&&matchMedia("(hover:hover) and (pointer:fine)").matches){let on=null;const kind=".nums button,.kpi,.dbox,.ttgrid a,.linkg a,.bacc .num div,.door";
    document.addEventListener("pointermove",e=>{const c=e.target.closest&&e.target.closest(kind);if(on&&on!==c){on.style.transform="";on=null}if(!c)return;on=c;c.classList.add("tilt");const r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;c.style.transform=`perspective(700px) rotateX(${(-y*12).toFixed(1)}deg) rotateY(${(x*14).toFixed(1)}deg) translateZ(8px)`},{passive:true})}
  let came=false;try{came=sessionStorage.getItem("bt-opening")==="1";sessionStorage.removeItem("bt-opening")}catch(e){}
  if(came&&!calm&&$("pn")){const o=document.createElement("div");o.className="opener";o.style.cssText="inset:0;border-radius:0";document.body.append(o);o.animate([{opacity:1},{opacity:0}],{duration:420,delay:80,fill:"both"}).finished.then(()=>o.remove());setTimeout(()=>enter(area()),120)}}
document.readyState==="loading"?document.addEventListener("DOMContentLoaded",ready):ready();
})();
