/* Facts for the assistant: Wikipedia for the text, Wikidata (over a billion free statements) for the numbers.
   Both are open to every browser without a key, an account or a cost. Nothing is made up: what they do not say is not shown. */
(function(root){
"use strict";
const UNIT={Q11573:["m",1],Q828224:["m",1000],Q174728:["m",.01],Q3710:["m",.3048],Q253276:["m",1609.344],Q712226:["km²",1],Q25343:["km²",1e-6],Q35852:["km²",.01],Q232291:["km²",2.589988],Q11570:["kg",1],Q191118:["kg",1000],Q199:["",1],Q577:["years",1],Q573:["days",1],Q25269:["°C",1],Q25267:["°C",1],Q180154:["km/h",1],Q3674704:["km/s",1],Q4917:["US$",1]};
/* Wikidata property: [name shown, a dated series is worth a chart] */
const NUM={P1082:["Population",true],P2044:["Height above sea level"],P2048:["Height"],P4511:["Depth"],P2043:["Length"],P2049:["Width"],P2386:["Diameter"],P2120:["Radius"],P2046:["Area"],P2067:["Mass"],P2052:["Speed"],P2146:["Orbital period"],P1120:["Deaths"],P1339:["Injured"],P1128:["Employees",true],P2139:["Revenue",true],P1092:["Number built"],P1083:["Capacity"],P1101:["Floors"]};
const DAY={P571:"Began",P585:"Date",P1619:"Opened",P619:"Launched",P620:"Landed",P569:"Born",P570:"Died",P576:"Ended"};
const nice=v=>v>=1e12?`${+(v/1e12).toFixed(2)} trillion`:v>=1e9?`${+(v/1e9).toFixed(2)} billion`:v>=1e7?`${+(v/1e6).toFixed(1)} million`:Number(+v.toPrecision(v>=1000?12:4)).toLocaleString("en",{maximumFractionDigits:2});
const shown=(v,u)=>u==="m"&&v>=1e4?`${nice(v/1000)} km`:u==="km²"&&v<.01?`${nice(v*1e6)} m²`:u==="US$"?`US$ ${nice(v)}`:u?`${nice(v)} ${u}`:nice(v);
const year=t=>{const m=/^([+-])(\d+)/.exec(t||"");return m?(+m[2])*(m[1]==="-"?-1:1):null};
const when=t=>{const m=/^([+-])(\d+)-(\d\d)-(\d\d)/.exec(t.time);if(!m)return"";const y=+m[2],bc=m[1]==="-"?" BCE":"";if(t.precision<9)return"";const M=["January","February","March","April","May","June","July","August","September","October","November","December"][+m[3]-1];return t.precision>=11&&M?`${+m[4]} ${M} ${y}${bc}`:t.precision===10&&M?`${M} ${y}${bc}`:`${y}${bc}`};
/* Numbers and dates of one Wikidata item. Best rank wins; two different undated values are not shown at all. */
function read(claims){const out=[],series=[],dates=[];
  for(const[p,[name,dated]]of Object.entries(NUM)){let all=(claims[p]||[]).filter(s=>s.rank!=="deprecated"&&s.mainsnak.datavalue).map(s=>{const v=s.mainsnak.datavalue.value,u=UNIT[String(v.unit).split("/").pop()]||(v.unit==="1"?["",1]:null),q=(s.qualifiers||{}).P585;return u&&{v:Number(v.amount)*u[1],u:u[0],y:q&&q[0].datavalue?year(q[0].datavalue.value.time):null,best:s.rank==="preferred",part:s.rank!=="preferred"&&Object.keys(s.qualifiers||{}).some(k=>["P518","P1013","P642"].includes(k))}}).filter(x=>x&&x.v>0&&!x.part);if(!all.length)continue;
    const best=all.some(x=>x.best)?all.filter(x=>x.best):all,now=best.filter(x=>x.y!=null).sort((a,b)=>b.y-a.y)[0]||(new Set(best.map(x=>x.v)).size===1?best[0]:null);if(now)out.push({p,name,v:now.v,u:now.u,y:now.y});
    if(dated){const by=new Map();for(const x of all)if(x.y!=null&&(!now||x.u===now.u))by.set(x.y,x.v);const ys=[...by.keys()].sort((a,b)=>a-b);if(ys.length>=4){const n=Math.min(7,ys.length),pick=[...new Set([...Array(n).keys()].map(i=>ys[Math.round(i*(ys.length-1)/(n-1))]))];series.push({name,u:now?now.u:"",rows:pick.map(y=>[String(y),by.get(y)])})}}}
  for(const[p,name]of Object.entries(DAY)){const s=(claims[p]||[]).filter(s=>s.rank!=="deprecated"&&s.mainsnak.datavalue),b=s.filter(x=>x.rank==="preferred"),c=b.length?b:s;if(c.length===1){const t=when(c[0].mainsnak.datavalue.value);if(t)dates.push({name,t})}}
  return{numbers:out,series,dates}}
/* The measures two subjects share, ready for a chart. */
const shared=(a,b)=>a.numbers.map(x=>{const y=b.numbers.find(z=>z.p===x.p&&z.u===x.u);return y&&{name:x.name,u:x.u,a:x.v,b:y.v}}).filter(Boolean);
if(typeof module!=="undefined"&&module.exports){module.exports={read,shared,shown,nice};return}

const get=async(host,q)=>{const r=await fetch(`https://${host}/w/api.php?${new URLSearchParams({format:"json",formatversion:"2",origin:"*",...q})}`,{signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error(r.status);return r.json()};
const page=(lang,q)=>get(`${lang}.wikipedia.org`,{action:"query",prop:"extracts|pageimages|pageprops|info|langlinks",exintro:"1",explaintext:"1",exsentences:"4",piprop:"thumbnail",pithumbsize:"360",inprop:"url",redirects:"1",lllimit:"max",...q}).then(d=>(d.query&&d.query.pages||[]).find(p=>!p.missing));
/* Finds the subject in the language it was typed in, then takes the English article, which has the most facts. */
async function find(q){const lang=/[\u0600-\u06ff]/.test(q)?"ur":/[\u0900-\u097f]/.test(q)?"hi":"en";
  let p=await page(lang,{generator:"search",gsrsearch:q,gsrlimit:"1"}).catch(e=>{if(lang==="en")throw e});
  if(!p&&lang!=="en")p=await page("en",{generator:"search",gsrsearch:q,gsrlimit:"1"});else if(p&&lang!=="en"){const en=(p.langlinks||[]).find(l=>l.lang==="en");if(en)p=await page("en",{titles:en.title})||p}
  if(!p||(p.pageprops||{}).disambiguation!==undefined)return null;
  const id=(p.pageprops||{}).wikibase_item;let facts={numbers:[],series:[],dates:[]};
  if(id)try{const d=await get("www.wikidata.org",{action:"wbgetentities",ids:id,props:"claims"});facts=read(d.entities[id].claims||{})}catch(e){}
  return{title:p.title,text:(p.extract||"").trim(),url:p.fullurl,image:p.thumbnail&&p.thumbnail.source,id,ur:((p.langlinks||[]).find(l=>l.lang==="ur")||{}).title,hi:((p.langlinks||[]).find(l=>l.lang==="hi")||{}).title,...facts}}
root.StudioFacts={find,words:(lang,title)=>page(lang,{titles:title,exsentences:"2"}).then(p=>(p&&p.extract||"").replace(/\([^()]*\)/g,"").replace(/\s+/g," ").trim()),shared,shown,nice};
})(typeof window!=="undefined"?window:globalThis);
