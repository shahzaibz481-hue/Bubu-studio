/* My Team: six workers with their real state, and the meeting in which they report it.
   The meeting (words, times, recording) is made on GitHub by documentary_v2/team.py; the states below it are worked out
   here from the same files the rest of the dashboard shows. A missing number is said to be missing, never 0.
     BubuTeam.open(element, data)   first time and after every refresh   */
(function(){
"use strict";
const HERE=new URL("team/",document.currentScript.src).href;
const WHO={sheru:["Sheru","Video editor","#f2a33a"],meenu:["Meenu","Script writer","#9b6be0"],rangeela:["Rangeela","Thumbnails","#2fb36b"],dakiya:["Dakiya","Posting","#6f9be0"],professor:["Professor","Views ka hisab","#c08a5a"],rani:["Rani","Brand deals","#e8682f"]};
const STEP={research:"research",script:"script",fact_check:"facts ka check",storyboard:"storyboard",voice:"awaz",render:"3D render",assembly:"editing",quality_check:"quality check",hosting:"upload",review:"aakhri check"};
const PNAME={youtube:"YouTube",tiktok:"TikTok",instagram:"Instagram",facebook:"Facebook"};
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),num=n=>Number(n).toLocaleString("en"),ms=d=>new Date(d||0).getTime()||0;
const when=t=>new Date(t).toLocaleString("en-GB",{timeZone:"Asia/Karachi",weekday:"short",hour:"numeric",minute:"2-digit",hour12:true}),face=k=>`<span class="face" style="--c:${WHO[k][2]}"><img src="${HERE}${k}.webp" alt="" width="104" height="104"><img src="${HERE}${k}-talk.webp" alt="" width="104" height="104"></span>`;
const mmss=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,"0")}`;
const film=t=>String(t||"").split(":")[0];

function states(d){
  const now=Date.now(),run=d.films.find(p=>p.status==="running"||p.status==="paused"),wait=d.videos.filter(i=>i.status==="ready_for_review"&&i.mode!=="sample"),f=(d.team||{}).facts,out={};
  if(run){const k=Object.keys(STEP),of=x=>((run.stages||{})[x]||{}).status,now_=k.find(x=>of(x)==="running");out.sheru=[`${film(run.title)} ki film ban rahi hai: ${k.length} mein se ${k.filter(x=>of(x)==="done").length} kaam ho gaye${now_?`. Abhi ${STEP[now_]} chal raha hai`:""}.`,"status","Har step dekhein"]}
  else out.sheru=wait.length?[`Film tayyar hai. ${wait.length} video${wait.length>1?"s":""} aap ke Approve ka intezar kar rahi ${wait.length>1?"hain":"hai"}.`,"pending","Videos dekhein"]:["Abhi koi film nahi ban rahi. Agli film shaam 6 bajay khud shuru hogi.","main","Purani films"];
  const h=d.health,next=!run&&f&&f.next_topic;out.meenu=[[next&&`Agla topic: ${next}.`,h&&h.scripts_ready!=null?`${h.scripts_ready} scripts tayyar hain aur ${num(h.topics_left||0)} topics baqi hain.`:"Scripts ki ginti abhi nahi mili."].filter(Boolean).join(" ")];
  const last=[...d.videos].filter(i=>(i.mode||"main")==="main"&&i.render_engine==="blender_3d"&&["ready_for_review","approved","published"].includes(i.status)).sort((a,b)=>ms(b.submitted_at)-ms(a.submitted_at))[0],own=last?d.videos.filter(i=>(i.main_production_id||i.production_id)===last.production_id&&/^https:/.test(i.thumbnail_url||"")).length:0;
  out.rangeela=[last?`${film(last.title)} ke ${own} thumbnail${own===1?"":"s"} tayyar hain.`:"Abhi koi thumbnail nahi bana.",last?"main":"",`Thumbnail dekhein`];
  const sent=d.log.filter(r=>r.status==="published"&&ms(r.publish_at)<=now&&ms(r.publish_at)>now-864e5).length,soon=d.log.filter(r=>["pending","scheduled"].includes(r.status)&&ms(r.publish_at)>now).sort((a,b)=>ms(a.publish_at)-ms(b.publish_at));
  out.dakiya=[`Pichle 24 ghante mein ${sent?`${sent} post gayin`:"koi post nahi gayi"}. ${soon.length?`Agli: ${PNAME[soon[0].platform]}, ${when(soon[0].publish_at)}. Kul ${soon.length} line mein hain.`:"Abhi koi post line mein nahi."}`,"approved","Posts dekhein"];
  const v=(f&&f.views)||{},p=Object.keys(v);out.professor=[p.length?`Documentaries: ${p.map(k=>`${PNAME[k]} par ${num(v[k])}`).join(", ")} views. Baqi platforms ke views abhi connected nahi.`:"Views ke number abhi mujhe nahi mile.","analytics","Poora hisab"];
  out.rani=["Brand ki email aaye to mujhe batayen, jawab ka draft main likhungi. Bhejenge aap khud.","draft","Jawab likhwayen"];return out}

/* ---------- the reply to a brand ---------- */
const WANT={short:["Sponsored Short","We can offer a sponsored Short of 30 to 60 seconds that fits a true story."],main:["Documentary ke andar mention","We can offer a short, clearly marked mention inside a documentary of 3 to 4 minutes."],unsure:["Email mein saaf nahi likha","Could you tell us which format you have in mind: a sponsored Short, or a short mention inside a documentary?"]};
function reply(brand,want,fans){const people=Object.keys(PNAME).filter(k=>fans[k]!=null).map(k=>`${PNAME[k]} ${num(fans[k])}`);
  return`Hello ${brand||"[brand]"} team,\n\nThank you for writing to Bubu Noir. We make 3D documentaries in everyday Urdu, with English titles and subtitles, about history, mysteries, science and real stories.\n\n${WANT[want][1]}\n\nBefore we agree on anything, please send us:\n1. The product or service and its website\n2. The countries you want to reach\n3. The date you have in mind\n4. Your budget and how you pay\n${people.length?`\nOur followers today: ${people.join(", ")}.\n`:""}\nEvery sponsored video is marked as sponsored, and we only say what we can check.\n\nKind regards,\nBubu Noir`}

/* ---------- the meeting ---------- */
let box=null,data=null,sound=null,clock=0,from=0,silent=false,playing=false,raf=0,held="";
const q=s=>box.querySelector(s),at=()=>silent?Math.min(clock+(playing?(performance.now()-from)/1000:0),data.team.seconds):sound?sound.currentTime:0;
function show(){
  const t=at(),L=data.team.lines,on=L.find(l=>t>=l.start&&t<l.end+.28),b=q(".words");
  for(const li of box.querySelectorAll(".seats li")){const me=!!on&&li.dataset.w===on.who&&(playing||t>0);li.classList.toggle("on",me);li.classList.toggle("open",me&&playing&&t<on.end&&Math.sin(t*41)+Math.sin(t*23)>-.1)}
  if(on&&(playing||t>0)&&b.dataset.t!==String(on.start)){b.dataset.t=on.start;b.innerHTML=`<b>${WHO[on.who][0]}</b>${esc(on.text)}`}
  const r=q("[type=range]");if(document.activeElement!==r||playing)r.value=t;q(".now").textContent=`${mmss(t)} / ${mmss(data.team.seconds)}`;q("[data-t=play]").textContent=playing?"Rokein":t>0&&t<data.team.seconds-.3?"Jari rakhein":"Meeting sunein";
  if(silent&&playing&&t>=data.team.seconds)stop(true)}
function tick(){if(!playing||!box.isConnected){if(playing)stop();return}show();raf=requestAnimationFrame(tick)}
function stop(end){if(silent&&playing)clock=end?0:at();playing=false;cancelAnimationFrame(raf);if(sound){sound.pause();if(end)sound.currentTime=0}if(box.isConnected)show()}
function mute(){if(silent)return;silent=true;clock=sound?sound.currentTime||0:0;from=performance.now();q(".note").hidden=false}
function start(){
  if(!sound&&!silent){sound=new Audio();sound.preload="auto";sound.src=/^https:\/\//.test(data.team.audio||"")?data.team.audio:"";sound.onended=()=>stop(true);sound.onerror=mute}
  playing=true;from=performance.now();if(sound&&!silent)sound.play().catch(e=>{if(e.name!=="AbortError"&&playing)mute()});tick()}
function seek(t){if(silent){clock=t;from=performance.now()}else if(sound)sound.currentTime=t;else{start();sound.currentTime=t}show()}

function meeting(){const t=data.team;return t&&t.lines?`<section class="call"><div class="top"><h2>Team meeting</h2><span>${when(t.made_at)}</span></div><ul class="seats">${Object.keys(WHO).map(k=>`<li data-w="${k}" style="--c:${WHO[k][2]}">${face(k)}<strong>${WHO[k][0]}</strong><small>${WHO[k][1]}</small></li>`).join("")}</ul><p class="words" aria-live="off"><b>Aap ki team</b>Button dabayen, sab apni asli report denge.</p><p class="note" hidden>Awaz load nahi hui, is liye meeting likhi hui chal rahi hai.</p><div class="deck"><button class="btn" data-t="play">Meeting sunein</button><input type="range" min="0" max="${Number(t.seconds)||1}" step="0.1" value="0" aria-label="Meeting mein jagah"><span class="now">0:00</span></div></section>`:`<section class="box"><h2>Team meeting</h2><p>Pehli meeting abhi tayyar ho rahi hai.</p></section>`}
function jobs(){const s=states(data);return Object.keys(WHO).map(k=>`<li>${face(k)}<h3>${WHO[k][0]}<small>${WHO[k][1]}</small></h3><p>${esc(s[k][0])}</p>${s[k][1]?`<button class="btn" ${s[k][1]==="draft"?'data-t="draft"':`data-go="${s[k][1]}"`}>${s[k][2]}</button>`:""}</li>`).join("")}
const form=()=>`<form><h2>Rani ka jawab brand ke liye</h2><label>Brand ka naam<input name="brand" maxlength="60" autocomplete="off"></label><label>Brand kya chahta hai<select name="want">${Object.keys(WANT).map(k=>`<option value="${k}">${WANT[k][0]}</option>`).join("")}</select></label><label>Jawab (aap badal sakte hain)<textarea name="text" spellcheck="false"></textarea></label><p>Koi brand pehle paise ya password maange to jawab na dein, woh dhoka hota hai.</p><div class="row"><button class="btn pr" type="button" data-t="copy">Copy karein</button><button class="btn" type="button" data-t="mail">Email app mein kholein</button></div></form>`;
function write(){const f=q("form");f.elements.text.value=reply(f.elements.brand.value.trim(),f.elements.want.value,data.fans||{})}

function open(el,d){
  data={videos:[],films:[],log:[],health:null,team:null,fans:{},...d};const news=(data.team||{}).made_at||"";
  if(box===el&&el.firstChild){if(news===held){q(".jobs").innerHTML=jobs();return}if(playing)return}
  if(playing)stop();box=el;held=news;sound=null;silent=false;clock=0;el.innerHTML=`${meeting()}<section style="display:grid;gap:12px"><h2>Abhi kaun kya kar raha hai</h2><ul class="jobs">${jobs()}</ul></section><section class="box" id="rani" hidden></section>`;
  el.oninput=e=>{if(e.target.type==="range")seek(Number(e.target.value));else if(["brand","want"].includes(e.target.name))write()};
  el.onclick=e=>{const b=e.target.closest("[data-t]");if(!b)return;const k=b.dataset.t;
    if(k==="play")playing?stop():start();
    if(k==="draft"){const r=q("#rani");if(!r.firstChild){r.innerHTML=form();r.querySelector("form").onsubmit=x=>x.preventDefault();write()}r.hidden=false;r.scrollIntoView({block:"start"});r.querySelector("input").focus({preventScroll:true})}
    if(k==="copy")navigator.clipboard.writeText(q("[name=text]").value).then(()=>{b.textContent="Copy ho gaya"},()=>{q("[name=text]").select()});
    if(k==="mail")location.href=`mailto:?subject=${encodeURIComponent("Collaboration with Bubu Noir")}&body=${encodeURIComponent(q("[name=text]").value)}`}}
window.BubuTeam={open,faces:()=>`<span aria-hidden="true">${Object.keys(WHO).map(k=>`<img src="${HERE}${k}.webp" alt="" width="46" height="46">`).join("")}</span>`};
})();
