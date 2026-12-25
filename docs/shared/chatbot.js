/* Studio assistant: plain rules, no AI and no paid service. It understands short commands in Roman Urdu, Urdu,
   Hindi and English, answers from the studio's own number files, and asks before it changes anything.
   Changes in Documentary Studio are filed on GitHub, where only the owner can confirm them. */
(function(){
"use strict";
/* ---------- understanding (no screen needed; tested in tests/chatbot.test.cjs) ---------- */
const W={
 youtube:["youtube","you tube","yutube","یوٹیوب","یو ٹیوب","यूट्यूब"],tiktok:["tiktok","tik tok","ٹک ٹاک","ٹکٹاک","टिकटॉक","टिक टॉक"],instagram:["instagram","insta","انسٹاگرام","انسٹا","इंस्टाग्राम","इंस्टा"],facebook:["facebook","fb","فیس بک","फेसबुक"],
 cartoon:["cartoon","کارٹون","कार्टून"],documentary:["documentary","documentry","documentri","ڈاکومنٹری","ڈاکیومنٹری","डॉक्यूमेंट्री"],
 approve:["approve","aproov","aprove","approv","manzoor","pass kar","اپروو","منظور","अप्रूव","मंज़ूर","मंजूर"],reject:["reject","rijekt","radd","na pasand","napasand","ریجیکٹ","رد کر","مسترد","रिजेक्ट"],revise:["revision","revise","tabdeeli","tabdili","badlao","dobara banao","dubara banao","theek karo","ریویژن","تبدیلی","دوبارہ بناؤ","रिवीजन","बदलाव"],
 topic:["topic","mauzu","mozu","ٹاپک","موضوع","टॉपिक","विषय"],avoid:["mat banana","mat banao","na banana","kabhi mat","avoid","مت بنانا","مت بناؤ","मत बनाना","मत बनाओ"],
 post:["posting","post","upload","پوسٹنگ","پوسٹ","اپلوڈ","पोस्टिंग","पोस्ट","अपलोड"],make:["production","video bana","videos bana","video banana","banana","banao","banna","ویڈیو بنا","ویڈیوز بنا","بنانا","بناؤ","वीडियो बना","बनाना","बनाओ"],
 off:["rok","band kar","band kr","band rakh","stop","pause","freeze","روک","بند کر","रोक","बंद कर"],on:["chalu","chala do","shuru","start","resume","khol do","on kar","on kr","چالو","شروع","चालू","शुरू"],now:["abhi","foran","now","ابھی","فوراً","अभी"],
 views:["views","view","dekha","ویوز","व्यूज"],likes:["likes","like","لائک","लाइक"],subs:["subscriber","subscribers","follower","followers","سبسکرائبر","فالوور","सब्सक्राइबर","फॉलोअर"],comments:["comment","کمنٹ","कमेंट"],
 best:["sab se zyada","sabse zyada","sab sa zyada","best","top","most viewed","hit","سب سے زیادہ","सबसे ज्यादा","सबसे ज़्यादा"],links:["link","لنک","लिंक"],
 status:["status","kya ban", "kia ban","ban rhi","ban rahi","ban raha","ban rha","bn rhi","bn rha","kahan tak","kitna hua","progress","کیا بن","بن رہی","بن رہا","स्टेटस","बन रही","बन रहा"],
 waiting:["pending","approval","intezar","review","مجھے کیا دیکھنا","انتظار","पेंडिंग"],when:["kab","when","time","schedule","kis waqt","کب","ٹائم","وقت","कब","टाइम"],
 week:["weekly","hafte","haftay","is week","week","ہفتے","हफ्ते"],shorts:["short","شارٹ","शॉर्ट"],parts:["part","پارٹ","पार्ट"],
 open:["khol","dikha","open","show","le chalo","jao","کھول","دکھا","खोल","दिखा"],help:["help","madad","kya kar sakt","kia kr skt","kya kya","commands","مدد","کیا کر سک","मदद","क्या कर सक"],
 hello:["salam","assalam","hello","hi","hey","سلام","ہیلو","नमस्ते","हैलो"],thanks:["shukriya","thanks","thank you","شکریہ","धन्यवाद","शुक्रिया"],auto:["auto","khud chun","apne aap","wapas normal","خود چن","ऑटो"],all:["sab","saari","sari","all","tamam","سب","सब"],
 main:["main","مین","मेन","asal","bari video","badi video"],change:["badal","rakho","rakh do","kar do","kr do","karo","kro","بدل","رکھ","بدلو","रख","बदल"]};
const DAY={Monday:["monday","peer","somwar","پیر","सोमवार"],Tuesday:["tuesday","mangal","منگل","मंगल"],Wednesday:["wednesday","budh","بدھ","बुध"],Thursday:["thursday","jumerat","jumeraat","جمعرات","गुरुवार"],Friday:["friday","juma","jumma","جمعہ","शुक्रवार"],Saturday:["saturday","hafta ke din","sanichar","ہفتہ","शनिवार"],Sunday:["sunday","itwar","اتوار","रविवार"]};
const DAYS=["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"];
const latin=w=>/^[a-z ]+$/.test(w);
const has=(t,k)=>(Array.isArray(k)?k:W[k]).some(w=>latin(w)?new RegExp(`(^|[^a-z])${w}${w.length<4?"([^a-z]|$)":""}`).test(t):t.includes(w));
const clean=s=>String(s||"").toLowerCase().replace(/[۰-۹]/g,c=>"۰۱۲۳۴۵۶۷۸۹".indexOf(c)).replace(/[०-९]/g,c=>"०१२३४५६७८९".indexOf(c)).replace(/[?؟!۔]/g," ").replace(/\s+/g," ").trim();
/* A studio day begins at 6 PM Pakistan time. */
const studioDay=(now,add=0)=>DAYS[new Date(now.getTime()-13*36e5+add*864e5+0).getUTCDay()];
function dayIn(t,now){for(const[d,w]of Object.entries(DAY))if(has(t,w))return d;const cal=a=>DAYS[new Date(now.getTime()+5*36e5+a*864e5).getUTCDay()];if(/parson|پرسوں|परसों/.test(t))return cal(2);if(/(^|[^a-z])(kal|tomorrow)([^a-z]|$)|کل|कल/.test(t))return cal(1);if(/(^|[^a-z])(aaj|aj|ajj|today)([^a-z]|$)|آج|आज/.test(t))return cal(0);return""}
/* The free text of a command: after a colon, or what is left when the command words are taken out. */
const NOISE=/\b(ka|ki|ke|ko|k|topic|mauzu|mozu|rakho|rakh|rakhna|do|den|dein|kar|kr|karo|kro|kardo|krdo|set|change|badal|badlo|pa|par|per|pr|yeh|ye|aaj|aj|kal|parson|monday|tuesday|wednesday|thursday|friday|saturday|sunday|peer|mangal|budh|jumerat|juma|jumma|itwar|next|agla|agli|video|videos|documentary|documentry|wali|wala|mat|na|banana|banao|bana|kabhi|avoid|about|on|the|for|to|of|is|hona|chahiye|chahiay|please|plz|b|bhi|tomorrow|today)\b/gi;
const NOISE2=/(^|\s)(کا|کی|کے|کو|ٹاپک|موضوع|رکھو|رکھ|دو|دیں|کر|کرو|بدل|پر|یہ|آج|کل|پرسوں|پیر|منگل|بدھ|جمعرات|جمعہ|ہفتہ|اتوار|ویڈیو|مت|بنانا|بناؤ|का|की|के|को|टॉपिक|रखो|दो|कर|आज|कल|मत|बनाना|बनाओ)(?=\s|$)/g;
function rest(raw){const c=raw.search(/[:：]/);if(c>=0)return raw.slice(c+1).trim();let s=raw.replace(/[?؟!۔.,]/g," ").replace(NOISE," ");for(let i=0;i<2;i++)s=s.replace(NOISE2," ");return s.replace(/\s+/g," ").trim()}
function pickVideo(t,items){const n=items.map(i=>({i,w:clean(i.title).split(/[^a-z0-9]+/).filter(w=>w.length>3&&!["the","part","that","with","from"].includes(w))}));const m=/part\s*(\d)/.exec(t),s=/short\s*(\d)/.exec(t);
  if(m){const x=items.filter(i=>i.mode==="clip"&&Number(i.part)===+m[1]);if(x.length)return[x[x.length-1]]}if(s){const x=items.filter(i=>i.mode==="short"&&new RegExp(`short-0?${s[1]}$`).test(i.production_id));if(x.length)return[x[x.length-1]]}
  const hits=n.map(x=>({i:x.i,h:x.w.filter(w=>t.includes(w)).length})).filter(x=>x.h).sort((a,b)=>b.h-a.h);if(hits.length)return hits.filter(x=>x.h===hits[0].h).map(x=>x.i);
  if(has(t,"main")||has(t,"documentary")){const x=items.filter(i=>(i.mode||"main")==="main");if(x.length)return x}if(has(t,"shorts"))return items.filter(i=>i.mode==="short");if(has(t,"parts"))return items.filter(i=>i.mode==="clip");return items}
function understand(raw,o={}){
  const t=clean(raw),now=o.now||new Date,items=o.items||[],p=["youtube","tiktok","instagram","facebook"].find(k=>has(t,k)),doc=o.studio!=="cartoon";
  if(!t)return{do:"help"};
  const ask=has(t,["kya","kia","kitne","kitni","kitna","kitnay","konsa","kaun","kon","کیا","کتنے","کتنی","کتنا","کون","क्या","कितने","कितनी","कौन"])||/[?؟]/.test(raw),act=["approve","reject","revise"].find(k=>has(t,k)),d=dayIn(t,now);
  if(act&&!ask){const from=act==="approve"?items.filter(i=>i.status==="ready_for_review"):items.filter(i=>["ready_for_review","approved"].includes(i.status));const c=raw.search(/[:：]/);return{do:"decide",act:act==="revise"?"revision":act,hits:pickVideo(t.split(/[:：]/)[0],from),note:c>=0?raw.slice(c+1).trim():""}}
  if(has(t,"avoid")){const x=rest(raw);return x.length>2?{do:"avoid",topic:x}:{do:"unclear",why:"avoid"}}
  if(has(t,"topic")||(d&&/[:：]/.test(raw))){if(has(t,"auto"))return{do:"topic",day:d||studioDay(now,1),topic:""};const x=rest(raw);if(!ask&&x.length>2&&(/[:：]/.test(raw)||has(t,"change")||d))return{do:"topic",day:d||studioDay(now,1),topic:x,guessed:!d};return{do:"week",day:d}}
  if(has(t,"post")&&has(t,"off"))return{do:"switch",what:"posting",on:false};
  if(has(t,"post")&&has(t,"on")&&!ask)return{do:"switch",what:"posting",on:true};
  if((has(t,"make")||has(t,"documentary"))&&has(t,"off"))return{do:"switch",what:"production",on:false};
  if((has(t,"make")||has(t,"documentary"))&&!ask&&has(t,"now"))return{do:"start"};
  if((has(t,"make"))&&!ask&&has(t,"on"))return{do:"switch",what:"production",on:true};
  if(has(t,"best"))return{do:"best",p,by:has(t,"likes")?"likes":"views"};
  if(["views","likes","subs","comments"].some(k=>has(t,k)))return{do:"numbers",p};
  if(has(t,"links"))return{do:"links",p};
  if(p)return{do:"open",tab:p};
  if(has(t,"cartoon")||(!doc&&has(t,"documentary")))return{do:"studio",to:has(t,"cartoon")?"cartoon":"documentary"};
  if(has(t,"when"))return{do:"when"};
  if(has(t,"waiting"))return{do:"waiting"};
  if(has(t,"status"))return{do:"status"};
  if(has(t,"week"))return{do:"week",day:d};
  if(has(t,"help"))return{do:"help"};
  if(has(t,"shorts"))return{do:"open",tab:"shorts"};if(has(t,"parts"))return{do:"open",tab:"parts"};
  if(has(t,"thanks"))return{do:"thanks"};if(has(t,"hello"))return{do:"help",hello:true};
  return{do:"unknown"}}
if(typeof module!=="undefined"&&module.exports){module.exports={understand,studioDay};return}

/* ---------- answers ---------- */
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),num=n=>n==null?null:Number(n).toLocaleString("en");
const WEEK={Monday:"History & Civilizations",Tuesday:"Mystery & Unsolved",Wednesday:"Science & Universe",Thursday:"Real Stories & Events",Friday:"Business & Billionaires",Saturday:"Hidden World & Geography",Sunday:"Hafte ka sab se zyada dekha gaya topic"};
let C,box,log;
const A=()=>window.BubuAccounts;
async function numbers(p,studio){const D=await A().load();const ps=p?[p]:Object.keys(A().NAME);return ps.map(k=>{const a=A().account(D,k),r=A().posts(D,k).filter(x=>x.studio===studio&&x.state==="posted"),s=f=>{const v=r.map(x=>x[f]).filter(x=>x!=null);return v.length?v.reduce((x,y)=>x+Number(y),0):null},bits=[];
  if(a.followers!=null)bits.push(`${num(a.followers)} ${k==="youtube"?"subscribers":"followers"}`);if(a.views!=null)bits.push(`${num(a.views)} total views`);bits.push(`${studio==="cartoon"?"cartoon":"documentary"} posts: ${r.length}`);if(r.length&&s("views")!=null)bits.push(`${num(s("views"))} views`);if(r.length&&s("likes")!=null)bits.push(`${num(s("likes"))} likes`);
  const y=a.rows[1];if(p&&y&&y.dv!=null)bits.push(`kal ke views: ${num(y.dv)}`);return`<b>${A().NAME[k]}</b>: ${bits.join(", ")}${a.followers==null?". Followers aur views ke liye account ek baar connect karna hoga":""}`}).join("<br>")}
const button=(t,f,main)=>{const b=document.createElement("button");b.type="button";b.textContent=t;if(main)b.className="go";b.onclick=()=>{b.parentElement.remove();f()};return b};
const say=(h,btns=[],me)=>{const m=document.createElement("div");m.className="msg"+(me?" me":"");m.innerHTML=h;log.append(m);if(btns.length){const r=document.createElement("div");r.className="btns";r.append(...btns);log.append(r)}log.scrollTop=log.scrollHeight};
const HELP={documentary:["Aaj kya ban raha hai?","Kitni videos approval ke liye hain?","YouTube ke views","Kal ka topic: Pyramids of Giza","Krakatoa approve karo","Posting rok do","TikTok kholo"],cartoon:["YouTube ke views","Sab se zyada dekhi gayi video","Facebook kholo","Links do","Documentary Studio kholo"]};
const file=(note,text)=>say(esc(text)+"<br><span class=\"sm\">GitHub khulega. Wahan sabz <b>Commit changes</b> dabayen, ek do minute mein ho jayega.</span>",[button("Haan, karo",()=>{C.command(note);say("GitHub khol diya hai. Commit changes dabane ke baad hi tabdeeli hogi.")},true),button("Nahi",()=>say("Theek hai, kuch nahi badla."))]);
const FROZEN="Cartoon Studio ki posting is waqt band hai, is liye yahan se approve ya post nahi hota. Views, links aur tabs ke liye pooch sakte hain.";
async function reply(raw){
  const doc=C.studio==="documentary",items=doc?C.queue().filter(i=>i.mode!=="sample"):[],r=understand(raw,{studio:C.studio,items}),name=i=>`${i.title}${i.mode==="short"?" (Short)":""}`;
  if(["decide","topic","avoid","switch","start","status","waiting","when","week"].includes(r.do)&&!doc){if(["decide","switch","topic","avoid"].includes(r.do))return say(FROZEN);if(r.do==="start")return say("Cartoon videos roz khud banti hain. Yahan se alag se shuru nahi hotin.");return say("Yeh Documentary Studio ki baat hai. Wahan chalein?",[button("Documentary Studio kholo",()=>C.studioTo("documentary"),true)])}
  switch(r.do){
  case"open":C.go(r.tab);return say(`${A().NAME[r.tab]||(r.tab==="parts"?"TikTok Parts":"Shorts")} khol diya.`);
  case"studio":if(r.to===C.studio)return say("Aap isi studio mein hain.");return C.studioTo(r.to);
  case"numbers":return say(await numbers(r.p,C.studio),r.p?[button(`${A().NAME[r.p]} kholo`,()=>C.go(r.p))]:[]);
  case"best":{const D=await A().load(),k=r.by,all=(r.p?[r.p]:Object.keys(A().NAME)).flatMap(p=>A().posts(D,p).filter(x=>x.studio===C.studio&&x[k]!=null).map(x=>({...x,p}))).sort((a,b)=>b[k]-a[k]).slice(0,3);return say(all.length?all.map((x,i)=>`${i+1}. <a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>: ${num(x[k])} ${k} (${A().NAME[x.p]})`).join("<br>"):"Abhi kisi posted video ke numbers nahi hain.")}
  case"links":return say((r.p?[r.p]:Object.keys(A().HOME)).map(p=>`${A().NAME[p]}: <a href="${A().HOME[p][1]}" target="_blank" rel="noopener">${esc(A().HOME[p][0])}</a>`).join("<br>"));
  case"waiting":{const w=items.filter(i=>i.status==="ready_for_review");return w.length?say(`${w.length} video aap ke approval ka intezar kar rahi ${w.length>1?"hain":"hai"}:<br>`+w.map(i=>esc(name(i))).join("<br>"),[button("Dekhein",()=>C.go("pending"),true)]):say("Is waqt koi video approval ke liye nahi hai.")}
  case"status":{const on=C.production().filter(p=>p.status==="running");if(!on.length)return say("Is waqt koi video nahi ban rahi. Kaam roz shaam 6 baje shuru hota hai.");return say(on.map(p=>{const s=Object.entries(p.stages||{}).find(([,v])=>v.status==="running");return`<b>${esc(p.title)}</b> ban rahi hai${s?`, abhi: ${esc(C.stage(s[0]))}`:""}.`}).join("<br>"),[button("Poora status",()=>C.go("status"))])}
  case"when":{const n=C.posts().filter(x=>["pending","scheduled"].includes(x.status)&&new Date(x.publish_at)>new Date).sort((a,b)=>new Date(a.publish_at)-new Date(b.publish_at)).slice(0,5);return say("Videos roz shaam 6 baje banna shuru hoti hain aur subah 9 baje tak dashboard par aani chahiye.<br>"+(n.length?"Agli posts:<br>"+n.map(x=>`${A().NAME[x.platform]||esc(x.platform)}: ${esc(x.title)}, ${new Date(x.publish_at).toLocaleString("en-GB",{timeZone:"Asia/Karachi",weekday:"short",hour:"numeric",minute:"2-digit",hour12:true})}`).join("<br>"):"Abhi koi post schedule nahi hai."))}
  case"week":{const s=await C.schedule(),line=d=>`${d}: ${esc(s[d]||WEEK[d])}`;return say((r.day?[r.day]:["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]).map(line).join("<br>")+"<br><span class=\"sm\">Badalne ke liye likhein, jaise: Monday ka topic: Taj Mahal</span>")}
  case"topic":return r.topic?file({command:"topic",day:r.day,topic:r.topic},`${r.day} ki documentary "${r.topic}" par banegi. Script sirf bharose wale sources se banegi. Agar sources na milein ya yeh topic pehle ban chuka ho, to us din ka aam topic chalega.`):file({command:"topic",day:r.day,topic:""},`${r.day} ka topic studio khud chunega.`);
  case"avoid":return file({command:"avoid",topic:r.topic},`"${r.topic}" par koi documentary nahi banegi.`);
  case"switch":return r.what==="posting"?file({command:"posting",on:r.on},r.on?"Approved documentaries ki posting dobara chalu ho jayegi.":"Documentaries ki posting ruk jayegi. Jo YouTube, TikTok, Instagram ya Facebook par pehle se schedule ho chuki hain, woh nahi rukengi."):file({command:"production",on:r.on},r.on?"Roz shaam 6 baje video banna dobara chalu ho jayega.":"Roz shaam 6 baje nayi documentary nahi banegi, jab tak aap dobara chalu na karein.");
  case"start":return file({command:"start"},"Aaj ki documentary abhi banna shuru hogi. Agar aaj ki ban chuki ho to dusri nahi banegi.");
  case"decide":{const word={approve:"approve",reject:"reject",revision:"revision"}[r.act];if(!r.hits.length)return say(r.act==="approve"?"Approve karne ke liye abhi koi video nahi hai.":"Aisi koi video nahi mili.");if(r.hits.length>1)return say(`Kaunsi video ${word} karni hai?`,r.hits.slice(0,9).map(i=>button(name(i),()=>C.ask(i.production_id,r.act,r.note))));C.ask(r.hits[0].production_id,r.act,r.note);return say(`"${esc(name(r.hits[0]))}" ka ${word} box khol diya. Wahan tasdeeq karein.`)}
  case"thanks":return say("Khushi hui. Aur kuch chahiye to likh dein.");
  case"unclear":return say("Kis topic ke baare mein? Jaise: Bermuda Triangle par mat banana");
  case"help":return say(`${r.hello?"Walaikum salam. ":""}Aap likh ya bol sakte hain, maslan:`,HELP[C.studio].map(x=>button(x,()=>send(x))));
  default:return say("Yeh samajh nahi aaya. Main tay shuda kaam karta hun, AI nahi hun. In mein se koi azma lein:",HELP[C.studio].map(x=>button(x,()=>send(x))))}}
async function send(t){t=String(t||"").trim();if(!t)return;say(esc(t),[],true);try{await reply(t)}catch(e){say("Abhi data nahi mila. Internet dekh kar dobara likhein.")}}

/* ---------- screen ---------- */
const css=`#sc-open{position:fixed;right:16px;bottom:16px;z-index:60;min-height:52px;padding:0 20px;border:0;border-radius:26px;background:var(--pri,#fff);color:var(--on,#3b2115);font:600 1rem system-ui,sans-serif;box-shadow:0 5px 0 var(--side,#24120a),0 14px 24px rgba(0,0,0,.35);cursor:pointer}
#sc{position:fixed;right:16px;bottom:16px;z-index:61;width:min(400px,calc(100vw - 32px));height:min(600px,calc(100dvh - 32px));display:flex;flex-direction:column;background:var(--choco,#3b2115);color:var(--ink,#fff);border:1px solid rgba(var(--w,255,255,255),.28);border-radius:16px;overflow:hidden;font:400 .95rem/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}#sc[hidden]{display:none}#sc *{box-sizing:border-box}
#sc .hd{display:flex;justify-content:space-between;align-items:center;padding:8px 8px 8px 16px;border-bottom:1px solid rgba(var(--w,255,255,255),.2)}#sc button{font:inherit;color:inherit;min-height:44px;border:1px solid rgba(var(--w,255,255,255),.28);border-radius:10px;background:var(--lift2,#7a4526);padding:6px 14px;cursor:pointer;text-align:left}#sc button.go{background:var(--pri,#fff);border-color:var(--pri,#fff);color:var(--on,#3b2115);font-weight:600}
#sc .lg{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px;overscroll-behavior:contain}#sc .msg{align-self:flex-start;max-width:88%;background:var(--lift2,#7a4526);border-radius:4px 14px 14px 14px;padding:10px 14px;overflow-wrap:anywhere}#sc .msg.me{align-self:flex-end;background:var(--pri,#fff);color:var(--on,#3b2115);border-radius:14px 4px 14px 14px}#sc .msg a{color:inherit}#sc .sm{font-size:.85rem;color:rgba(var(--w,255,255,255),.85)}#sc .btns{display:flex;flex-wrap:wrap;gap:8px}
#sc form{display:flex;gap:8px;padding:10px;border-top:1px solid rgba(var(--w,255,255,255),.2)}#sc input{flex:1;min-width:0;font:inherit;font-size:16px;color:inherit;min-height:44px;padding:8px 12px;border-radius:10px;border:1px solid rgba(var(--w,255,255,255),.28);background:var(--lift,#24120a)}#sc .on{background:var(--pri,#fff);color:var(--on,#3b2115)}`;
function start(ctx){
  if(document.getElementById("sc"))return;C=ctx;document.head.insertAdjacentHTML("beforeend",`<style>${css}</style>`);
  document.body.insertAdjacentHTML("beforeend",`<button id="sc-open" type="button">Assistant</button><section id="sc" role="dialog" aria-label="Studio assistant" hidden><div class="hd"><strong>Assistant</strong><button type="button" id="sc-x">Close</button></div><div class="lg" role="log" aria-live="polite"></div><form><input id="sc-in" autocomplete="off" enterkeyhint="send" placeholder="Likhein ya bolein" aria-label="Message"><button type="button" id="sc-mic">Speak</button><button class="go">Send</button></form></section>`);
  box=document.getElementById("sc");log=box.querySelector(".lg");const inp=document.getElementById("sc-in"),op=document.getElementById("sc-open"),mic=document.getElementById("sc-mic");
  op.classList.add("i-chat");op.setAttribute("aria-label","Assistant");op.onclick=()=>{box.hidden=false;op.hidden=true;if(!log.childElementCount)reply("salam");inp.focus()};document.getElementById("sc-x").onclick=()=>{box.hidden=true;op.hidden=false;op.focus()};box.onkeydown=e=>{if(e.key==="Escape")document.getElementById("sc-x").click()};
  box.querySelector("form").onsubmit=e=>{e.preventDefault();const t=inp.value;inp.value="";send(t)};
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR)mic.hidden=true;else{let rec=null;mic.onclick=()=>{if(rec){rec.stop();return}rec=new SR();rec.lang="ur-PK";rec.interimResults=false;rec.onresult=e=>{inp.value=[...e.results].map(r=>r[0].transcript).join(" ")};rec.onerror=()=>say("Awaaz nahi suni ja saki. Mic ki ijazat dekh lein ya likh dein.");rec.onend=()=>{rec=null;mic.classList.remove("on");mic.textContent="Speak";if(inp.value.trim())box.querySelector("form").requestSubmit()};mic.classList.add("on");mic.textContent="Stop";rec.start()}}}
window.StudioChat={start,understand};
})();
