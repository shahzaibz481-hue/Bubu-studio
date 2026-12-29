/* Account tabs for both studios: YouTube, TikTok, Instagram and Facebook, each with its own posts, history,
   views, likes, engagement and links. Reads only the public number files the studios already keep; a number a
   platform does not give us is shown as "not available", never as 0.
     BubuAccounts.open(element, "youtube", "cartoon" | "documentary")   */
(function(){
"use strict";
const REPO="shahzaibz481-hue/Bubu-studio",ROOT=new URL("../",document.currentScript.src).href,RAW=`https://raw.githubusercontent.com/${REPO}/`,V2=RAW+"documentary-studio-v2/data/doc_v2/";
const NAME={youtube:"YouTube",tiktok:"TikTok",instagram:"Instagram",facebook:"Facebook"};
const HOME={youtube:["Bubu Noir","https://www.youtube.com/channel/UCRm4t-WrvIHlI-j2H7KZDEA"],tiktok:["@bubutoonss","https://www.tiktok.com/@bubutoonss"],instagram:["@bubu_noirs","https://www.instagram.com/bubu_noirs/"],facebook:["Bubu Toons","https://www.facebook.com/1277090715692566"]};
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const link=u=>/^https:\/\//.test(u||"")?esc(u):"",num=n=>n==null?"–":Number(n).toLocaleString("en"),ms=d=>d?new Date(d).getTime()||0:0;
const when=d=>d?new Date(d).toLocaleString("en-GB",{timeZone:"Asia/Karachi",day:"numeric",month:"short",hour:"numeric",minute:"2-digit",hour12:true}):"";
const pktDay=d=>new Date(ms(d)+5*36e5).toISOString().slice(0,10);
const sum=(rows,k)=>{const v=rows.map(r=>r[k]).filter(x=>x!=null);return v.length?v.reduce((a,b)=>a+Number(b),0):null};
const ytId=u=>(/(?:v=|youtu\.be\/|shorts\/)([\w-]{11})/.exec(u||"")||[])[1]||"",ttId=u=>(/video\/(\d{8,})/.exec(u||"")||[])[1]||"",tail=u=>String(u||"").replace(/\/+$/,"").split("/").pop();

/* ---------- data ---------- */
const get=async(u,d)=>{try{const r=await fetch(u+(u.includes("?")?"&":"?")+"t="+Date.now(),{cache:"no-store",signal:AbortSignal.timeout(12000)});return r.ok?await r.json():d}catch(e){return d}};
let cache=null,at=0;
function load(force){if(cache&&!force&&Date.now()-at<12e4)return cache;at=Date.now();
  return cache=Promise.all([get(ROOT+"batches.json",{}),get(ROOT+"channel.json",{}),get(ROOT+"channel_audit.json",{}),get(ROOT+"facebook.json",{}),get(ROOT+"daily_stats.json",{}),get(ROOT+"shared/tiktok_links.json",{}),get(RAW+"main/data/stats/history.json",{}),get(V2+"publish_log.json",[]),get(V2+"review_queue.json",[]),get(V2+"tiktok_stats.json",{}),get(V2+"growth.json",{})])
    .then(([batches,channel,audit,facebook,daily,tt,history,log,queue,pub,growth])=>publicTikTok({batches:batches.batches||[],channel,audit,facebook:ownFacebook(facebook,growth),daily,tt,days:history.days||{},log,queue},pub))}
/* The documentaries' Facebook numbers are read by the documentary studio itself. The older counter fills in the cartoons.
   Its error text can repeat what was sent to Facebook, so it is never shown as it is: a key must not reach the page. */
function ownFacebook(F,g){
  const mine=((g||{}).videos||[]).filter(v=>v.platform==="facebook"),by=new Map(mine.map(v=>[String(v.video_id),v])),old=(F.videos||[]).map(v=>{const x=by.get(String(v.id));by.delete(String(v.id));return x?{...v,...given(x.numbers)}:v});
  const add=[...by.values()].map(v=>({id:String(v.video_id),title:v.title,url:v.url,created:v.published_at,published:true,film:true,...given(v.numbers)})),people=((g||{}).followers||{}).facebook;
  return{...F,videos:[...old,...add],followers:F.followers??people,updated:mine.length&&!(ms(F.updated)>ms(g.checked_at))?g.checked_at:F.updated,error:F.error?(mine.length?null:String(F.error).replace(/[A-Za-z0-9_-]{40,}/g,"(hidden)")):null}}
const given=n=>Object.fromEntries(["views","likes","comments"].filter(k=>(n||{})[k]!=null).map(k=>[k,n[k]]));
/* Until TikTok is connected, the counters on its public pages are used: the studio reads them itself. */
function publicTikTok(D,pub){if(((D.daily.platforms||{}).tiktok||{}).available||!pub.checked_at)return D;
  const days={...D.days},ds=Object.keys(pub.days||{}).sort();ds.forEach((d,i)=>{days[d]={...days[d],tiktok:{available:true,followers:pub.days[d].followers,views_total:pub.days[d].views_total,videos:i===ds.length-1?pub.videos:{}}}});
  return{...D,days,daily:{...D.daily,platforms:{...D.daily.platforms,tiktok:{available:true,followers:pub.followers,updated:pub.checked_at}}}}}

/* One shape for every post: {title,url,when,state,studio,kind,views,likes,comments,shares} */
const KIND={main:"Main video",short:"Short",clip:"Part",collection:"Long film"},key=k=>/^short/.test(k)?"Short":/^tiktok/.test(k)?"TikTok video":k==="main"?"Main video":"Video";
function posts(D,p){
  const rows=[],newest=Object.keys(D.days).sort().reverse().map(d=>(D.days[d][p]||{})).find(x=>x.available&&Object.keys(x.videos||{}).length)||{videos:{}};
  const docs=(D.log||[]).filter(r=>r.platform===p),kind=r=>r.mode==="clip"?(/Part \d/.exec(r.title)||["Part"])[0]:KIND[r.mode]||"Video";
  const doc=(r,n={})=>rows.push({title:r.title,url:r.url,when:r.publish_at,studio:"documentary",kind:kind(r),state:r.status==="scheduled"&&ms(r.publish_at)<Date.now()?(r.url?"posted":"unconfirmed"):r.status==="published"?"posted":r.status,error:r.error,views:n.views,likes:n.likes,comments:n.comments,shares:n.shares});
  const items=f=>D.batches.forEach(b=>Object.entries(b[f]||{}).forEach(([k,u])=>rows.push(card(b,k,u))));
  const card=(b,k,u)=>{const i=(b.items||[]).find(x=>x.key===k)||{};return{title:i.title||key(k),url:u,when:b.date+"T12:00:00+05:00",studio:"cartoon",kind:key(k),state:"posted"}};
  if(p==="youtube"){
    const mine=new Map(docs.map(r=>[ytId(r.url),r])),cartoon=new Map();D.batches.forEach(b=>Object.entries(b.links||{}).forEach(([k,u])=>cartoon.set(ytId(u),k)));
    for(const v of(D.audit.videos||[])){const r=mine.get(v.id),secs=(m=>m?(+m[1]||0)*3600+(+m[2]||0)*60+(+m[3]||0):0)(/PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/.exec(v.duration||""));
      if(r){doc(r,v);continue}
      rows.push({title:v.title,url:"https://www.youtube.com/watch?v="+v.id,when:v.publishAt||v.published,studio:cartoon.has(v.id)||v.kids||/cartoon|mishi|bobo|bubu(?!\s*noir)|churail/i.test(v.title)?"cartoon":"other",kind:cartoon.has(v.id)?key(cartoon.get(v.id)):secs<=180?"Short":"Video",state:v.privacy==="public"?"posted":v.publishAt?"scheduled":v.privacy==="unlisted"?"unlisted":"private",views:v.views,likes:v.likes,comments:v.comments})}
    const seen=new Set((D.audit.videos||[]).map(v=>v.id));docs.filter(r=>!seen.has(ytId(r.url))).forEach(r=>doc(r))}
  else if(p==="facebook"){
    const mine=new Map(docs.map(r=>[tail(r.url),r]));
    for(const v of(D.facebook.videos||[])){const n={views:v.views,likes:v.likes,comments:v.comments},r=mine.get(v.id);if(r){mine.delete(v.id);doc(r,n)}
      else rows.push({title:v.title||"Facebook video",url:v.url,when:v.scheduled?(typeof v.scheduled==="number"?v.scheduled*1e3:v.scheduled):v.created,studio:v.film?"documentary":v.batch?"cartoon":"other",kind:v.key?key(v.key):"Video",state:v.published===false?"scheduled":"posted",...n})}
    mine.forEach(r=>doc(r))}
  else if(p==="tiktok"){
    items("tt_links");for(const r of rows){const m=/^scheduled:(.+)/.exec(r.url),k=m&&D.tt[m[1]];if(m)Object.assign(r,k&&k!=="stopped"?{url:k}:{url:"",state:k==="stopped"?"stopped":"unknown"});
      const i=ttId(r.url);if(i){r.when=Number(BigInt(i)>>32n)*1e3;Object.assign(r,pick(newest.videos[i]))}}
    docs.forEach(r=>doc(r,pick(newest.videos[ttId(r.url)])))}
  else{
    items("ig_links");const by=new Map(Object.values(newest.videos).map(v=>[tail(v.url),v]));for(const r of rows)Object.assign(r,pick(by.get(tail(r.url))));
    D.batches.forEach(b=>Object.entries(b.ig_errors||{}).forEach(([k,e])=>rows.push({...card(b,k,""),state:"failed",error:e})));docs.forEach(r=>doc(r,pick(by.get(tail(r.url)))))}
  return rows}
const pick=v=>v?{views:v.views,likes:v.likes,comments:v.comments,shares:v.shares}:{};

/* The whole account, both studios together. */
function account(D,p){
  const day=(D.daily.platforms||{})[p]||{},out={followers:null,views:null,videos:null,updated:null,rows:[]};
  if(p==="youtube")Object.assign(out,{followers:D.channel.hidden?null:D.channel.subs,views:D.channel.views,videos:D.channel.videos,updated:D.channel.updated});
  else if(p==="facebook")Object.assign(out,{followers:D.facebook.followers,updated:D.facebook.updated,likes:D.facebook.likes});
  else Object.assign(out,{followers:day.followers,updated:day.updated});
  const per={};if(p==="facebook")(D.facebook.history||[]).forEach(h=>per[pktDay(h.t)]={f:h.followers,v:null});else Object.entries(D.days).forEach(([d,x])=>{const y=x[p];if(y&&y.available)per[d]={f:y.followers,v:y.views_total}});
  const ds=Object.keys(per).sort();out.rows=ds.map((d,i)=>{const b=per[ds[i-1]]||{},c=per[d],df=(a,z)=>a==null||z==null?null:a-z;return{d,f:c.f,v:c.v,df:df(c.f,b.f),dv:df(c.v,b.v)}}).reverse();return out}

/* What is missing and the one step that fixes it. */
function gap(D,p){
  if(p==="facebook"){if(D.facebook.error)return`Facebook did not answer: ${esc(D.facebook.error)}`;if((D.facebook.videos||[]).length&&D.facebook.videos.every(v=>v.views==null))return"Facebook hides view counts because the Page key does not have the read_insights permission yet. Likes and comments are shown."}
  if(p==="tiktok"||p==="instagram"){const x=(D.daily.platforms||{})[p]||{};if(!x.available)return`Posts and links are shown. ${NAME[p]} gives views, likes and followers for free only after the account is connected once. <a href="${ROOT}${p}.html">Connect ${NAME[p]}</a>`}
  return""}

/* ---------- screen ---------- */
const STATE={posted:["Posted","ok"],published:["Posted","ok"],scheduled:["Scheduled","wa"],pending:["Waiting for its time","wa"],paused:["Posting is switched off","wa"],posting:["Uploading","wa"],stopped:["Not posted: cartoon posting is frozen","mu"],private:["Private, not posted","mu"],unlisted:["Unlisted","mu"],failed:["Not posted","bad"],check:["Please check","bad"],withdrawn:["Stopped","mu"],unconfirmed:["Time has passed, not confirmed yet","wa"],unknown:["Status not known","mu"]};
const WAIT=["scheduled","pending","posting","paused"];
const css=`.bacc{--t:var(--ink,var(--tx));--m:var(--soft,var(--mu));--b:var(--stroke,var(--bd));--p:var(--s2,var(--sf2));color:var(--t);display:grid;gap:16px;min-width:0}.bacc a{color:inherit;text-underline-offset:3px}.bacc h3,.bacc h4,.bacc p{margin:0}.bacc h3{font-size:1.2rem}.bacc h4{font-size:1rem}
.bacc .top{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline}.bacc .mut{color:var(--m);font-size:.875rem;line-height:1.45}.bacc .num{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:8px}.bacc .num div{background:var(--p);border-radius:12px;padding:12px 14px;font-size:.875rem;color:var(--m)}.bacc .num b{display:block;font-size:1.5rem;line-height:1.25;color:var(--t);font-variant-numeric:tabular-nums}
.bacc .note{border:1px solid var(--b);border-radius:12px;padding:12px 14px;font-size:.9rem;line-height:1.5}.bacc .bar{display:flex;flex-wrap:wrap;gap:8px}.bacc select,.bacc .more{font:inherit;font-size:.9rem;min-height:44px;padding:8px 12px;border-radius:10px;border:1px solid var(--b);background:var(--p);color:var(--t);max-width:100%;cursor:pointer}.bacc select option{color:#111;background:#fff}
.bacc ul{list-style:none;margin:0;padding:0}.bacc li{padding:12px 0;border-top:1px solid var(--b);display:grid;gap:4px}.bacc li a.tt,.bacc li .tt{font-weight:600;overflow-wrap:anywhere;line-height:1.4}.bacc .kv{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.875rem;color:var(--m);font-variant-numeric:tabular-nums}.bacc .kv b{color:var(--t);font-weight:600}
.bacc .ok{color:var(--ok,#2a9d63)}.bacc .wa{color:var(--wa,#c98a1b)}.bacc .bad{color:var(--ba,#d9534f)}.bacc .mu{color:var(--m)}.bacc table{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums}.bacc th,.bacc td{text-align:right;padding:8px 6px;border-top:1px solid var(--b)}.bacc th{color:var(--m);font-weight:500}.bacc th:first-child,.bacc td:first-child{text-align:left}`;
const view={};   // chosen filter, order and list length per tab
function html(D,p,studio){
  const v=view[p]||(view[p]={who:studio,sort:"new",n:15}),all=posts(D,p),mine=all.filter(r=>v.who==="all"||r.studio===v.who),out=mine.filter(r=>r.state==="posted"),wait=mine.filter(r=>WAIT.includes(r.state)).sort((a,b)=>ms(a.when)-ms(b.when)),acc=account(D,p),need=gap(D,p);
  const views=sum(out,"views"),likes=sum(out,"likes"),comments=sum(out,"comments"),shares=sum(out,"shares"),act=(likes||0)+(comments||0)+(shares||0),rate=views?(act/views*100).toFixed(1)+"%":"–";
  const list=mine.filter(r=>!WAIT.includes(r.state)).sort((a,b)=>v.sort==="new"?ms(b.when)-ms(a.when):(b[v.sort]??-1)-(a[v.sort]??-1)),word=v.who==="all"?"All posts":v.who==="cartoon"?"Cartoon posts":"Documentary posts";
  const row=r=>{const s=STATE[r.state]||[r.state,"mu"],u=link(r.url);return`<li>${u?`<a class="tt" href="${u}" target="_blank" rel="noopener">${esc(r.title)}</a>`:`<span class="tt">${esc(r.title)}</span>`}<div class="kv"><span class="${s[1]}">${s[0]}</span><span>${esc(r.kind)}</span>${r.when?`<span>${when(r.when)}</span>`:""}</div>${r.state==="posted"&&[r.views,r.likes,r.comments,r.shares].some(x=>x!=null)?`<div class="kv"><span><b>${num(r.views)}</b> views</span><span><b>${num(r.likes)}</b> likes</span><span><b>${num(r.comments)}</b> comments</span>${r.shares!=null?`<span><b>${num(r.shares)}</b> shares</span>`:""}</div>`:""}${r.error?`<div class="mut">${esc(r.error)}</div>`:""}</li>`};
  return`<div class="top"><h3>${NAME[p]}</h3><a href="${HOME[p][1]}" target="_blank" rel="noopener">${esc(HOME[p][0])}</a>${acc.updated?`<span class="mut">Updated ${when(acc.updated)}</span>`:""}</div>
${need?`<div class="note">${need}</div>`:""}
<section><h4>Whole account</h4><p class="mut" style="margin:2px 0 10px">Both studios post to this same account.</p><div class="num"><div><b>${num(acc.followers)}</b>${p==="youtube"?"Subscribers":"Followers"}</div>${acc.views!=null?`<div><b>${num(acc.views)}</b>Total views</div>`:""}${acc.videos!=null?`<div><b>${num(acc.videos)}</b>Public videos</div>`:""}${acc.likes!=null?`<div><b>${num(acc.likes)}</b>Page likes</div>`:""}</div></section>
<section style="display:grid;gap:10px"><div class="bar"><select data-ba="who" aria-label="Which posts">${[["documentary","Documentary posts"],["cartoon","Cartoon posts"],["all","All posts on this account"]].map(([k,t])=>`<option value="${k}" ${v.who===k?"selected":""}>${t}</option>`).join("")}</select><select data-ba="sort" aria-label="Order">${[["new","Newest first"],["views","Most views"],["likes","Most likes"]].map(([k,t])=>`<option value="${k}" ${v.sort===k?"selected":""}>${t}</option>`).join("")}</select></div>
<div class="num"><div><b>${num(out.length)}</b>Posted</div><div><b>${num(views)}</b>Views</div><div><b>${num(likes)}</b>Likes</div><div><b>${num(comments)}</b>Comments</div>${shares!=null?`<div><b>${num(shares)}</b>Shares</div>`:""}<div><b>${rate}</b>Engagement</div></div></section>
${acc.rows.length&&p==="youtube"?`<section><h4>Views per day</h4>${chart(acc.rows)}</section>`:""}
${wait.length?`<section><h4>Coming up</h4><ul>${wait.map(row).join("")}</ul></section>`:""}
<section><h4>${word}: history</h4>${list.length?`<ul>${list.slice(0,v.n).map(row).join("")}</ul>${list.length>v.n?`<button type="button" class="more" data-ba="more">Show more (${list.length-v.n})</button>`:""}`:`<p class="mut" style="margin-top:8px">${v.who==="documentary"?`No documentary has been posted on ${NAME[p]} yet. After you approve a video, it appears here with its time and link.`:"Nothing here yet."}</p>`}</section>
${acc.rows.length?`<section><h4>Account by day</h4><table><thead><tr><th>Day</th><th>${p==="youtube"?"Subscribers":"Followers"}</th>${p==="facebook"?"":"<th>Views that day</th>"}</tr></thead><tbody>${acc.rows.slice(0,14).map(r=>`<tr><td>${new Date(r.d+"T12:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short"})}</td><td>${num(r.f)}${r.df?` <span class="${r.df>0?"ok":"bad"}">(${r.df>0?"+":""}${r.df})</span>`:""}</td>${p==="facebook"?"":`<td>${num(r.dv)}</td>`}</tr>`).join("")}</tbody></table></section>`:""}`}

/* Views gained per day: one white line, the exact day under the finger. The table of days is its text version. */
function chart(rows){const R=rows.filter(r=>r.dv!=null).slice(0,14).reverse();if(R.length<3)return`<p class="mut">The chart appears after a few days of numbers.</p>`;
  const top=Math.max(1,...R.map(r=>r.dv)),x=i=>i/(R.length-1)*100,y=v=>100-Math.max(0,v)/top*92,d=t=>new Date(t+"T12:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short"}),line=R.map((r,i)=>`${i?"L":"M"}${x(i).toFixed(2)} ${y(r.dv).toFixed(2)}`).join(""),best=R.reduce((a,r,i)=>r.dv>R[a].dv?i:a,0);
  return`<div class="plot" role="img" aria-label="Views gained per day, ${d(R[0].d)} to ${d(R[R.length-1].d)}. Highest: ${num(R[best].dv)} on ${d(R[best].d)}. Latest: ${num(R[R.length-1].dv)}." data-pts="${esc(JSON.stringify(R.map((r,i)=>[x(i),y(r.dv),`${d(r.d)}: ${num(r.dv)} views`])))}"><div style="position:relative;padding-top:34px"><div style="position:relative"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="g" d="M0 100H100M0 54H100M0 8H100" vector-effect="non-scaling-stroke" fill="none"/><path class="a" d="${line}L100 100L0 100Z"/><path class="l" d="${line}"/></svg></div><i class="dot" hidden></i></div><span class="tip" hidden></span><div class="x"><span>${d(R[0].d)}</span><span>Views per day</span><span>${d(R[R.length-1].d)}</span></div></div>`}
function point(e){const p=e.target.closest&&e.target.closest(".plot");if(!p)return;const P=JSON.parse(p.dataset.pts),r=p.getBoundingClientRect(),at=(e.clientX-r.left)/r.width*100;show(p,P.reduce((a,q)=>Math.abs(q[0]-at)<Math.abs(a[0]-at)?q:a))}
function show(p,q){const s=p.querySelector("svg"),d=p.querySelector(".dot"),t=p.querySelector(".tip");d.hidden=t.hidden=false;d.style.left=q[0]+"%";d.style.top=34+q[1]/100*s.clientHeight+"px";t.textContent=q[2];const w=t.offsetWidth/2,W=p.clientWidth;t.style.left=Math.min(W-w,Math.max(w,q[0]/100*W))+"px"}
document.addEventListener("pointermove",point,{passive:true});document.addEventListener("pointerdown",point,{passive:true});
new MutationObserver(()=>document.querySelectorAll(".plot:not([data-on])").forEach(p=>{p.dataset.on="1";const P=JSON.parse(p.dataset.pts);show(p,P.reduce((a,q)=>q[1]<a[1]?q:a))})).observe(document.documentElement,{childList:true,subtree:true});

let live=null;
async function open(el,p,studio,force){
  if(!document.getElementById("ba-css"))document.head.insertAdjacentHTML("beforeend",`<style id="ba-css">${css}</style>`);
  live={el,p,studio};el.classList.add("bacc");if(!el.childElementCount)el.innerHTML=`<p class="mut">Loading ${NAME[p]}…</p>`;
  const D=await load(force);if(!live||live.el!==el||live.p!==p||!el.isConnected)return;
  const paint=()=>{const f=document.activeElement&&document.activeElement.dataset.ba;el.innerHTML=(D.batches.length||D.log.length?"":`<div class="note">Some numbers could not be loaded. Please check the internet connection.</div>`)+html(D,p,studio);if(f){const x=el.querySelector(`[data-ba=${f}]`);if(x)x.focus({preventScroll:true})}};paint();
  el.onchange=e=>{const k=e.target.dataset.ba;if(k){view[p][k]=e.target.value;view[p].n=15;paint()}};
  el.onclick=e=>{if(e.target.dataset.ba==="more"){view[p].n+=30;paint()}}}
window.BubuAccounts={open,load,posts,account,chart,NAME,HOME};
setInterval(()=>{if(live&&live.el.isConnected&&live.el.offsetParent&&!document.hidden&&!(document.activeElement&&live.el.contains(document.activeElement)))open(live.el,live.p,live.studio,true)},3e5);
})();
