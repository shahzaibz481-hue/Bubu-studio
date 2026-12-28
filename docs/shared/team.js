/* My Team: a manager and eight employees. The owner calls a meeting at any hour, speaks or types, the right one answers
   with a voice and does the work: plain rules (team_brain.js), the studio's assistant (chatbot.js) and the browser's own
   voice, so no AI, no account and no cost. What changes something is asked first and filed on GitHub like every decision.
   Below it: the recorded report (documentary_v2/team.py), the given work, and what everybody is doing now.
     BubuTeam.open(element, data)   first time and after every refresh   */
(function(){
"use strict";
const B=window.TeamBrain,WHO=B.WHO,HERE=new URL("team/",document.currentScript.src).href,PNAME=Object.fromEntries(Object.entries(B.PF).map(([k,v])=>[k,v[0]]));
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),num=n=>Number(n).toLocaleString("en");
const when=t=>new Date(t).toLocaleString("en-GB",{timeZone:"Asia/Karachi",weekday:"short",hour:"numeric",minute:"2-digit",hour12:true}),face=k=>`<span class="face" style="--c:${WHO[k][2]}"><img src="${HERE}${k}.webp" alt="" width="104" height="104"><img src="${HERE}${k}-talk.webp" alt="" width="104" height="104"></span>`;
const mmss=s=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,"0")}`;
let box=null,data=null,S=null;const q=s=>box.querySelector(s);

/* ---------- the reply to a brand ---------- */
const WANT={short:["Sponsored Short","We can offer a sponsored Short of 30 to 60 seconds that fits a true story."],main:["Documentary ke andar mention","We can offer a short, clearly marked mention inside a documentary of 3 to 4 minutes."],unsure:["Email mein saaf nahi likha","Could you tell us which format you have in mind: a sponsored Short, or a short mention inside a documentary?"]};
function reply(brand,want,fans){const people=Object.keys(PNAME).filter(k=>fans[k]!=null).map(k=>`${PNAME[k]} ${num(fans[k])}`);
  return`Hello ${brand||"[brand]"} team,\n\nThank you for writing to Bubu Noir. We make 3D documentaries in everyday Urdu, with English titles and subtitles, about history, mysteries, science and real stories.\n\n${WANT[want][1]}\n\nBefore we agree on anything, please send us:\n1. The product or service and its website\n2. The countries you want to reach\n3. The date you have in mind\n4. Your budget and how you pay\n${people.length?`\nOur followers today: ${people.join(", ")}.\n`:""}\nEvery sponsored video is marked as sponsored, and we only say what we can check.\n\nKind regards,\nBubu Noir`}

/* ---------- the voices: the phone or computer reads the lines, each worker in an own pitch ---------- */
const TONE={mahesh:[.72,.98],professor:[.55,.94],pintu:[1.45,1.12],gulabo:[1.5,1.04],dakiya:[1.05,1.08],meenu:[1.28,1.02],sheru:[.85,1.06],rangeela:[1.65,1.1],rani:[1.4,.97]};
const synth=window.speechSynthesis,Mic=window.SpeechRecognition||window.webkitSpeechRecognition;
let mute_=false,turnId=0,lit=0;
const nap=n=>new Promise(r=>setTimeout(r,n)),hindi=()=>{const v=synth?synth.getVoices():[];return v.find(x=>/^hi/i.test(x.lang)&&/google/i.test(x.name))||v.find(x=>/^hi/i.test(x.lang))};
function light(who,on){clearInterval(lit);for(const li of box.querySelectorAll(".seats li")){const me=on&&li.dataset.w===who;li.classList.toggle("on",!!me);li.classList.remove("open");if(me)lit=setInterval(()=>li.classList.toggle("open",Math.random()>.42),105)}}
/* One line aloud. When the device has no voice for it, the words stay on the screen as long as it takes to read them. */
const aloud=(l,id)=>new Promise(done=>{let over=false,guard;const end=()=>{if(over)return;over=true;clearTimeout(guard);done()},read=()=>{if(!over)guard=setTimeout(end,Math.min(6000,700+l.ro.length*42))};
  if(mute_||!synth||!l.hi)return read();const v=hindi(),u=new SpeechSynthesisUtterance(l.hi);u.lang="hi-IN";if(v)u.voice=v;else if(synth.getVoices().length){mute_=true;q(".live .note").hidden=false;return read()}
  [u.pitch,u.rate]=TONE[l.who];u.onend=end;u.onerror=e=>{if(id!==turnId)return end();if(!/interrupt|cancel/.test(e.error||"")){mute_=true;q(".live .note").hidden=false;clearTimeout(guard);read()}else end()};
  let begun=false;u.onstart=()=>{begun=true;clearTimeout(guard);guard=setTimeout(end,4000+l.hi.length*160)};guard=setTimeout(()=>{if(!begun&&!over){mute_=true;synth.cancel();if(id===turnId)q(".live .note").hidden=false;read()}},3500);aloud.u=u;synth.speak(u)});
async function talk(lines,id){for(const l of lines){if(id!==turnId||!live)return false;bubble(l.who,esc(l.ro));light(l.who,true);await aloud(l,id);if(id===turnId)light("",false);await nap(120)}return id===turnId&&live}
const hush=()=>{turnId++;if(synth)synth.cancel();if(box)light("",false);return turnId};

/* ---------- the live meeting ---------- */
let live=false,last="",turn=0,pending=null,ear=null,ears=false,quiet_=0;
function bubble(who,html,buttons){const L=q(".talk"),d=document.createElement("div");d.className=who==="me"?"me":"say";if(who!=="me")d.style.setProperty("--c",WHO[who][2]);d.innerHTML=`${who==="me"?"":`<b>${WHO[who][0]}</b>`}<div>${html}</div>`;if(buttons&&buttons.length){const r=document.createElement("div");r.className="row";r.append(...buttons);d.append(r)}L.append(d);while(L.children.length>60)L.firstChild.remove();L.scrollTop=L.scrollHeight;return d}
const chip=t=>{const b=document.createElement("button");b.type="button";b.className="btn";b.textContent=t;b.onclick=()=>hear(t);return b};
function status(t){q(".live .state").textContent=t}
function mic(){const b=q("[data-t=mic]");if(b){b.classList.toggle("hot",!!ear);b.setAttribute("aria-pressed",!!ear);b.lastChild.textContent=ear?"Sun rahe hain":"Bolein"}}
/* Listens for one sentence. After an answer it listens again by itself until twice nothing is said. */
function listen(){
  if(!live||!Mic||ear)return;const r=new Mic,id=turnId;let got="";r.lang="hi-IN";r.interimResults=true;r.maxAlternatives=1;ear=r;mic();status("Boliye, team sun rahi hai");
  r.onresult=e=>{got=[...e.results].map(x=>x[0].transcript).join(" ").trim();status(got);if(e.results[e.results.length-1].isFinal)r.stop()};
  r.onerror=e=>{if(/not-allowed|service/.test(e.error)){ears=false;status("Mic ki ijazat nahi mili. Browser mein is site ke liye Microphone Allow karein, ya neeche likh dein.");r.bad=true}else if(e.error==="network"){ears=false;status("Awaz sunne ke liye internet chahiye. Neeche likh dein.");r.bad=true}};
  r.onend=()=>{if(ear===r)ear=null;mic();if(!live||r.off)return;if(got){quiet_=0;hear(got)}else if(ears&&++quiet_<2&&id===turnId)listen();else if(!r.bad){ears=false;status("Bolne ke liye Bolein dabayen, ya neeche likh dein")}};
  try{r.start()}catch(e){ear=null;mic()}}
function deaf(){if(ear){ear.off=true;const r=ear;ear=null;try{r.abort()}catch(e){}mic()}}
async function call(){
  if(playing)stop();live=true;mute_=false;last="";pending=null;quiet_=0;ears=!!Mic;box.classList.add("in");q(".talk").replaceChildren();q(".live .note").hidden=true;for(const e of box.querySelectorAll(".live .off"))e.hidden=true;for(const e of box.querySelectorAll(".live .up"))e.hidden=false;
  if(!Mic){q("[data-t=mic]").hidden=true}const id=hush();status("Team aa rahi hai");q(".live").scrollIntoView({block:"start"});[...box.querySelectorAll(".seats li")].forEach((li,i)=>setTimeout(()=>li.classList.add("here"),i*130));
  if(await talk(B.JOIN,id)){const n=S.waiting?[{who:"mahesh",ro:S.states.mahesh[0],hi:S.states.mahesh[1]}]:[];if(await talk(n,id))ready()}}
function ready(){if(!live)return;if(ears)listen();else status(Mic?"Bolne ke liye Bolein dabayen, ya neeche likh dein":"Is browser mein mic nahi chalta. Neeche likh dein, ya Chrome mein kholein.")}
function leave(){live=false;hush();deaf();pending=null;box.classList.remove("in");for(const li of box.querySelectorAll(".seats li"))li.classList.remove("here");for(const e of box.querySelectorAll(".live .off"))e.hidden=false;for(const e of box.querySelectorAll(".live .up"))e.hidden=true}
async function hear(raw){
  raw=String(raw||"").trim();if(!raw||!live)return;deaf();const id=hush();bubble("me",esc(raw));status("");turn++;
  const C=window.StudioChat,c=B.called(raw),r=c.text&&C?C.understand(c.text):{do:"help"};let t=B.talk(raw,r,S,{turn,last,pending:!!pending});const ask=pending;if(t.act!=="yes")pending=null;last=(t.lines[t.lines.length-1]||{}).who||last;
  if(t.act==="yes"){pending=null;
    // Without the saved key GitHub has to open a page, and a browser allows that only after a tap.
    if(ask.saved||ask.tapped)ask.yes.click();else{pending=ask;if(await talk([{who:ask.who,ro:"Boss, bas ek dafa \"Haan, karo\" button daba dein. GitHub aap ki tasdeeq ke liye khulega.",hi:"बॉस, बस एक दफ़ा हाँ करो वाला बटन दबा दें। गिटहब आपकी तसदीक़ के लिए खुलेगा।"}],id))ready()}return}
  if(t.act==="no"&&ask){const row=ask.yes.parentElement;if(row)row.remove()}
  let extra=null,early=[];const sink=(html,btns=[],me)=>{if(me||!live)return;if(early)return early.push([html,btns]);bubble(last,html,btns);if(btns.length===2&&/^Haan/.test(btns[0].textContent))pending={yes:btns[0],who:last,saved:!!(C.context().saved&&C.context().saved())}};
  const work=t.full&&C?C.ask(c.text,sink).then(x=>{extra=x},()=>{extra={failed:true}}):null;
  if(t.advice)bubble(last,S.advice.length?`<ul>${S.advice.slice(0,3).map(a=>`<li>${esc(a.text)}<br><small>${esc(a.proof||"")}</small></li>`).join("")}</ul>`:"Do din baad behtar pata chalega.",[go("analytics","Poora hisab")]);
  let ok=await talk(t.lines,id);await work;if(!ok||id!==turnId)return;const held_=early;early=null;held_.forEach(x=>sink(...x));
  if(extra&&extra.failed)ok=await talk([{who:last,ro:"Boss, internet se jawab nahi aaya. Thori der baad dobara poochhein.",hi:"बॉस, इंटरनेट से जवाब नहीं आया। थोड़ी देर बाद दोबारा पूछें।"}],id);
  else if(t.fact)ok=await talk([await told(extra&&extra.fact,r)],id);
  if(!ok)return;
  if(t.go)bubble(last,"",[go(t.go,`${PNAME[t.go]||{parts:"TikTok Parts",shorts:"Shorts",analytics:"Poora hisab"}[t.go]||"Tab"} kholein`)]);
  if(t.help)bubble(last,"Aise bolein ya dabayen:",B.TRY.map(chip));
  if(t.act==="draft"){brandForm();ears=false}
  if(t.act==="end")return leave();
  if(document.querySelector("dialog[open]")){status("Pehle khuli hui list par faisla karein");return}
  ready()}
const go=(k,t)=>{const b=document.createElement("button");b.type="button";b.className="btn";b.dataset.go=k;b.textContent=t;return b};
/* What Wikipedia said, in words that can be read aloud. */
async function told(p,r){const F=window.StudioFacts,none={who:"meenu",ro:"Boss, is ka jawab Wikipedia par nahi mila. Naam zara saaf bata dein.",hi:"बॉस, इसका जवाब विकिपीडिया पर नहीं मिला। नाम ज़रा साफ़ बता दें।"};
  if(r.do==="compare")return{who:"meenu",ro:"Yeh raha dono ka muqabla Boss.",hi:"ये रहा दोनों का मुक़ाबला बॉस।"};if(!p||!p.text)return none;const name=p.hi||p.title,one=r.metric&&(p.numbers||[]).find(n=>n.p===r.metric||(r.metric==="P2044"&&n.p==="P2048"));
  if(one){const v=F.shown(one.v,one.u);return{who:"meenu",ro:`${p.title}: ${v}.`,hi:`${name}, ${v.replace(/,/g,"").replace(/\bkm²/," वर्ग किलोमीटर").replace(/\bkm\b/," किलोमीटर").replace(/\bm\b/," मीटर")}।`}}
  let hi="";if(p.hi)hi=await F.words("hi",p.hi).catch(()=>"");if(hi.length>260)hi=hi.slice(0,260).replace(/[^।]*$/,"")||hi.slice(0,200);
  return{who:"meenu",ro:hi?`Boss, ${p.title} ke baare mein Wikipedia yeh kehta hai: ${hi}`:`Boss, ${p.title} ke baare mein yeh mila. Neeche parh lein.`,hi:hi||`बॉस, ${name} के बारे में ये मिला। नीचे पढ़ लें।`}}

/* ---------- the work he gave ---------- */
const LIST="bt-work",mine=()=>{try{return JSON.parse(localStorage.getItem(LIST)||"[]")}catch(e){return[]}},keep=x=>{try{localStorage.setItem(LIST,JSON.stringify(x.slice(-12)))}catch(e){}};
const same=(a,b)=>["command","day","topic","on","platform"].every(k=>(a[k]??"")===(b[k]??""));
document.addEventListener("studio-work",e=>{if(!B.work(e.detail))return;keep([...mine(),{at:Date.now(),note:e.detail}]);if(box&&box.isConnected){pending=null;paint();if(live){const w=B.work(e.detail),id=turnId;setTimeout(()=>{if(live&&id===turnId&&!ear){last=w.who;talk([{who:w.who,ro:"Theek hai Boss, kaam pakar liya. Ho jaye to khud bataunga.".replace("bataunga",/^(meenu|gulabo|rani)$/.test(w.who)?"bataungi":"bataunga"),hi:`ठीक है बॉस, काम पकड़ लिया। हो जाए तो ख़ुद ${/^(meenu|gulabo|rani)$/.test(w.who)?"बताऊँगी":"बताऊँगा"}।`}],id).then(x=>x&&ready())}},150)}}});
function given(){
  const done=(data.done||[]).filter(r=>r.result==="recorded"&&B.work(r)),wait=mine().filter(m=>!done.some(r=>same(r,m.note)&&Date.parse(r.timestamp)>m.at-6e4));
  return[...wait.map(m=>({...B.work(m.note),at:m.at,ok:false})),...done.map(r=>({...B.work(r),at:Date.parse(r.timestamp),ok:true}))].sort((a,b)=>b.at-a.at).slice(0,6)}
function finished(){const done=(data.done||[]).filter(r=>r.result==="recorded"),all=mine(),got=all.filter(m=>!m.told&&done.some(r=>same(r,m.note)&&Date.parse(r.timestamp)>m.at-6e4));if(!got.length)return;keep(all.map(m=>got.includes(m)?{...m,told:true}:m));
  if(live){deaf();const id=hush();talk(got.map(m=>{const w=B.work(m.note);last=w.who;return{who:w.who,ro:w.done[0],hi:w.done[1]}}),id).then(x=>x&&ready())}}
const works=()=>{const w=given();return w.length?`<ul class="given">${w.map(x=>`<li><img src="${HERE}${x.who}.webp" alt="" width="40" height="40" style="background:${WHO[x.who][2]}"><span>${esc(x.text)}<small>${WHO[x.who][0]}, ${when(x.at)}</small></span><em class="${x.ok?"ok":""}">${x.ok?"Ho gaya":Date.now()-x.at>9e5?"Tasdeeq baqi":"Ho raha hai"}</em></li>`).join("")}</ul>`:`<p>Abhi koi kaam nahi diya. Meeting bulayen aur bolein, jaise: Taj Mahal par film banao.</p>`};

/* ---------- the recorded report ---------- */
let sound=null,clock=0,from=0,silent=false,playing=false,raf=0,held="";
const at=()=>silent?Math.min(clock+(playing?(performance.now()-from)/1000:0),data.team.seconds):sound?sound.currentTime:0;
function show(){
  const t=at(),L=data.team.lines,on=L.find(l=>t>=l.start&&t<l.end+.28),b=q(".report .words");
  for(const li of box.querySelectorAll(".seats li")){const me=!!on&&li.dataset.w===on.who&&(playing||t>0);li.classList.toggle("on",me);li.classList.toggle("open",me&&playing&&t<on.end&&Math.sin(t*41)+Math.sin(t*23)>-.1)}
  if(on&&(playing||t>0)&&b.dataset.t!==String(on.start)){b.dataset.t=on.start;b.innerHTML=`<b>${(WHO[on.who]||["Team"])[0]}</b>${esc(on.text)}`}
  const r=q("[type=range]");if(document.activeElement!==r||playing)r.value=t;q(".now").textContent=`${mmss(t)} / ${mmss(data.team.seconds)}`;q("[data-t=play]").textContent=playing?"Rokein":t>0&&t<data.team.seconds-.3?"Jari rakhein":"Aaj ki report sunein";
  if(silent&&playing&&t>=data.team.seconds)stop(true)}
function tick(){if(!playing||!box.isConnected){if(playing)stop();return}show();raf=requestAnimationFrame(tick)}
function stop(end){if(silent&&playing)clock=end?0:at();playing=false;cancelAnimationFrame(raf);if(sound){sound.pause();if(end)sound.currentTime=0}if(box.isConnected)show()}
function mute(){if(silent)return;silent=true;clock=sound?sound.currentTime||0:0;from=performance.now();q(".report .note").hidden=false}
function start(){
  if(live)leave();
  if(!sound&&!silent){sound=new Audio();sound.preload="auto";sound.src=/^https:\/\//.test(data.team.audio||"")?data.team.audio:"";sound.onended=()=>stop(true);sound.onerror=mute}
  playing=true;from=performance.now();if(sound&&!silent)sound.play().catch(e=>{if(e.name!=="AbortError"&&playing)mute()});tick()}
function seek(t){if(silent){clock=t;from=performance.now()}else if(sound)sound.currentTime=t;else{start();sound.currentTime=t}show()}


/* ---------- the page ---------- */
const seat=k=>`<li data-w="${k}" style="--c:${WHO[k][2]}">${face(k)}<strong>${WHO[k][0]}</strong><small>${WHO[k][1]}</small></li>`;
const live_=()=>`<section class="call live"><div class="top"><h2>Team meeting</h2><button class="btn up" data-t="leave" hidden>Khatam karein</button></div><ul class="seats">${B.TEAM.map(seat).join("")}</ul>
<div class="off"><p>Team 24 ghante haazir hai. Bulayen, bolein ya likhein: jis ka kaam hai wohi jawab dega aur kaam karega.</p><button class="btn big" data-t="call">Meeting bulayen</button></div>
<div class="talk up" hidden aria-live="polite"></div><p class="note" hidden>Is phone mein Hindi awaz nahi mili, is liye team likh kar jawab de rahi hai.</p>
<div class="deck up" hidden><button class="btn big" data-t="mic" aria-pressed="false"><svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4Zm7-4a7 7 0 0 1-6 6.9V21h-2v-3.1A7 7 0 0 1 5 11h2a5 5 0 0 0 10 0h2Z"/></svg><span>Bolein</span></button><p class="state" role="status"></p></div>
<form class="line up" hidden data-f="say"><input name="say" maxlength="300" autocomplete="off" aria-label="Team ko likhein" placeholder="Ya yahan likhein"><button class="btn" type="submit">Bhejein</button></form></section>`;
const report=()=>{const t=data.team;return t&&t.lines?`<section class="call report"><div class="top"><h2>Aaj ki report</h2><span>${when(t.made_at)}</span></div><p class="words" aria-live="off"><b>Recording</b>Team ki apni report, unki asli awaz mein.</p><p class="note" hidden>Awaz load nahi hui, is liye report likhi hui chal rahi hai.</p><div class="deck"><button class="btn" data-t="play">Aaj ki report sunein</button><input type="range" min="0" max="${Number(t.seconds)||1}" step="0.1" value="0" aria-label="Report mein jagah"><span class="now">0:00</span></div></section>`:""};
const jobs=()=>B.TEAM.map(k=>{const s=S.states[k];return`<li>${face(k)}<h3>${WHO[k][0]}<small>${WHO[k][1]}</small></h3><p>${esc(s[0])}</p>${s[2]?`<button class="btn" ${s[2]==="draft"?'data-t="draft"':`data-go="${s[2]}"`}>${s[3]}</button>`:""}</li>`}).join("");
const form=()=>`<form><h2>Rani ka jawab brand ke liye</h2><label>Brand ka naam<input name="brand" maxlength="60" autocomplete="off"></label><label>Brand kya chahta hai<select name="want">${Object.keys(WANT).map(k=>`<option value="${k}">${WANT[k][0]}</option>`).join("")}</select></label><label>Jawab (aap badal sakte hain)<textarea name="text" spellcheck="false"></textarea></label><p>Koi brand pehle paise ya password maange to jawab na dein, woh dhoka hota hai.</p><div class="row"><button class="btn pr" type="button" data-t="copy">Copy karein</button><button class="btn" type="button" data-t="mail">Email app mein kholein</button></div></form>`;
function write(){const f=q("#rani form");f.elements.text.value=reply(f.elements.brand.value.trim(),f.elements.want.value,data.fans||{})}

function brandForm(){const r=q("#rani");if(!r.firstChild){r.innerHTML=form();r.querySelector("form").onsubmit=x=>x.preventDefault();write()}r.hidden=false;r.scrollIntoView({block:"start"});r.querySelector("input").focus({preventScroll:true})}
function paint(){q(".jobs").innerHTML=jobs();q(".works").innerHTML=works()}

function open(el,d){
  data={videos:[],films:[],log:[],done:[],rules:{},health:null,team:null,fans:{},...d};S=B.states(data);const news=(data.team||{}).made_at||"";
  if(box===el&&el.firstChild){paint();finished();if(news!==held&&!playing&&q(".report")){held=news;sound=null;silent=false;clock=0;q(".report").outerHTML=report()}return}
  if(live&&box)leave();if(playing)stop();box=el;held=news;sound=null;silent=false;clock=0;el.innerHTML=`${live_()}<section class="box"><h2>Aap ke diye hue kaam</h2><div class="works"></div></section><section class="box" id="rani" hidden></section><section style="display:grid;gap:12px"><h2>Abhi kaun kya kar raha hai</h2><ul class="jobs"></ul></section>${report()}`;paint();finished();
  if(synth)synth.getVoices();
  el.oninput=e=>{if(e.target.type==="range")seek(Number(e.target.value));else if(["brand","want"].includes(e.target.name))write()};
  q("[data-f=say]").onsubmit=e=>{e.preventDefault();const i=e.target.elements.say,t=i.value;i.value="";ears=false;hear(t)};
  el.onclick=e=>{const b=e.target.closest("[data-t]"),p=e.target.closest(".live .seats li");if(p&&live)return hear(WHO[p.dataset.w][0]);if(!b)return;const k=b.dataset.t;
    if(k==="call")call();if(k==="leave")hear("meeting khatam");
    if(k==="mic"){if(ear){ears=false;deaf();status("Bolne ke liye Bolein dabayen, ya neeche likh dein")}else{hush();ears=true;quiet_=0;listen()}}
    if(k==="play")playing?stop():start();
    if(k==="draft")brandForm();
    if(k==="copy")navigator.clipboard.writeText(q("[name=text]").value).then(()=>{b.textContent="Copy ho gaya"},()=>{q("[name=text]").select()});
    if(k==="mail")location.href=`mailto:?subject=${encodeURIComponent("Collaboration with Bubu Noir")}&body=${encodeURIComponent(q("[name=text]").value)}`}}
addEventListener("pagehide",()=>{if(synth)synth.cancel()});
/* Nobody listens in the background: another tab of the dashboard ends the meeting, a hidden page switches the mic off. */
setInterval(()=>{if(live&&!box.isConnected)leave()},1000);
document.addEventListener("visibilitychange",()=>{if(!live)return;if(document.hidden){hush();deaf();ears=false}else ready()});
document.addEventListener("close",()=>{if(live&&box.isConnected&&!ear)ready()},true);
window.BubuTeam={open,busy:()=>mine().some(m=>!m.told&&Date.now()-m.at<9e5),faces:()=>`<span aria-hidden="true">${B.TEAM.map(k=>`<img src="${HERE}${k}.webp" alt="" width="46" height="46">`).join("")}</span>`};
})();
