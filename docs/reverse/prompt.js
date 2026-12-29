/* Scenes and characters become prompts for Google Flow. Pure functions: the page and the test suite both use them.
   What Flow can make was read on Google's own help page (support.google.com/flow/answer/16352836) on 28 December 2026. */
export const MODELS={
 omni:{name:"Omni Flash 1.2",lengths:[3,4,5,6,7,8,9,10],refs:6,note:"3 to 10 seconds without a subscription"},
 omnipro:{name:"Omni Flash 1.2 (subscription)",lengths:[3,4,5,6,7,8,9,10,11,12,13,14,15],refs:6,note:"3 to 15 seconds with a Google AI plan"},
 veo:{name:"Veo 3.1 Lite",lengths:[4,6,8],refLengths:[8],refs:3,note:"4, 6 or 8 seconds; only 8 seconds when reference images are attached"}};
export const FIELDS=[["description","What happens"],["composition","Starting composition"],["action","Character action"],["expression","Facial expression and lips"],["size","Shot size"],["angle","Camera angle"],["camera","Camera movement"],["place","Background and place"],["light","Lighting"],["grade","Colour grading"],["effects","Visual effects"],["audio","Sound"],["transition","Transition"]];
const cap=s=>s?s[0].toUpperCase()+s.slice(1):"",end=s=>{s=String(s||"").trim();return s?/[.!?"]$/.test(s)?s:s+".":""},join=(...a)=>a.filter(Boolean).join(" ");
export const sec=t=>(Math.round(t*1000)/1000).toFixed(3);
export function clock(t){let m=Math.round(t*1000);const h=Math.floor(m/36e5);m-=h*36e5;const a=Math.floor(m/6e4);m-=a*6e4;const p=(x,n=2)=>String(x).padStart(n,"0");return(h?h+":":"")+`${p(a)}:${p(Math.floor(m/1000))}.${p(m%1000,3)}`}
const an=s=>(/^[aeiou]/i.test(s)?"an ":"a ")+s;

/* ---- what the measurements say, as text the owner can change ---- */
export function auto(s){
  const v=s.see||{},r=s.read||{},best=(k,m)=>r[k]&&r[k][0]&&r[k][0][1]>=m?r[k][0][0]:"",o={},who=v.count>1?`${v.count} people`:v.count===1?"one person":v.subject?an(v.subject):"";
  const place=best("place",.42),size=v.size||best("size",.5);
  o.size=size||"";o.angle=best("angle",.5)||"eye level";o.camera=s.camera.label+(v.follow?", tracking shot that follows the character":"");
  const steps=[v.path,...(v.body||[]),v.head&&v.head!=="facing the camera"?v.head:"",v.follow?"stays in the same part of the frame while the camera follows":""].filter(Boolean);
  o.action=steps.join(", ")||(v.count||v.subject?"holds the pose, small natural movement":s.own&&s.own.part>.3?"something in the picture moves by itself":"no character; only the place is seen");
  o.expression=[v.expression,v.lips&&v.lips!=="mouth mostly still"?v.lips:""].filter(Boolean).join(", ");
  o.composition=[who&&v.position?`${who} ${v.position}`:who,v.sizeShare&&v.sizeShare<.98?`about ${Math.round(v.sizeShare*100)}% of the frame height`:"",v.head==="facing the camera"?"facing the camera":""].filter(Boolean).join(", ")||"the place fills the frame";
  o.place=place;o.light=[best("time",.5),s.light.light].filter(Boolean).join(", ");o.grade=s.light.grade+(s.colours&&s.colours.length?`; main colours ${[...new Set(s.colours.slice(0,4).map(c=>c.name))].join(", ")}`:"");
  const fx=(r.effect||[]).filter(e=>e[0]!=="none"&&e[1]>.45).map(e=>e[0]);if(s.focus){if(/shallow/.test(s.focus.depth))fx.push(s.focus.depth);if(s.focus.blur)fx.push("motion blur on the fast movement")}o.effects=fx.join(", ");
  o.audio=s.sound?s.sound.summary:"";o.transition=`in: ${s.cutIn}; out: ${s.cutOut}`;
  o.description=s.caption||cap(who||"the place itself")+(place?`, background: ${place}`:"");return o}
export const zoomNote=s=>/push in|pull out/.test(s.camera.label)?s.camera.parallax>.6?"Near and far things move differently, so the camera itself probably moves (dolly).":"This can be a dolly or a zoom. The picture alone does not show which.":"";
export const field=(s,k)=>s.edit&&s.edit[k]!=null?s.edit[k]:auto(s)[k]||"";
export const hasCharacter=s=>s.replace!=null?s.replace:!!(s.see&&(s.see.count||["dog","cat","bird","horse","cow","sheep","elephant","bear","teddy bear"].includes(s.see.subject)))||PEOPLE.test(s.caption||"");

/* ---- the old subject out, the chosen character in ---- */
const NOUN="men|man|women|woman|boys|boy|girls|girl|persons|person|people|children|child|kids|kid|baby|lady|ladies|gentleman|guy|figure|character|characters|soldiers?|workers?|player|dancer|singer|actor|actress|surfer|couple",BEAST="cat|kitten|dog|puppy|bird|horse|cow|sheep|elephant|bear|monkey|rabbit|robot|creature|monster|doll|teddy bear";
export const PEOPLE=new RegExp(`\\b(${NOUN}|${BEAST})\\b`,"i");
const ONSCREEN=/\b(words?|text|writing|written|watermarks?|logo|captions?|subtitles?|letters|numbers?|font|title)\b|\b(dots|border|bar|line)\b.*\b(screen|picture|image|photo)\b/i,LOOKS=/\b(is|are|was) (also )?(wearing|dressed)\b|\bha(s|ve) (?:(?:a|an|the|on|long|short|dark|light|brown|black|blonde?|red|curly|straight|grey|gray|white|blue|pink|green|yellow|small|big|her|his|their) )*(hair|beard|mustache|moustache|hat|cap|glasses|sunglasses|skin|eyes|ponytail|scarf|helmet|jacket|shirt|dress|coat|suit)\b|\b(hair|beard|dress|shirt|jacket|pants|shoes|jeans) (is|are)\b/i;
export function clean(text){const seen=new Set();return String(text||"").replace(/\b(A|An|The) (close[- ]up |blurry |blurred )?(picture|image|photo|photograph|screenshot|animated image|animation|cartoon) (of|shows|showing) /gi,"").replace(/\bThe (?:image|picture|photo) is (an? )(?:(?:graphic|drawing|rendering|illustration|picture|view) of (?:an? |the )?)/gi,(m,a)=>"A ").replace(/\bThere appears? to be (an?|the|one)\b/g,"There is $1").replace(/\bThere appears? to be\b/g,"There are").replace(/\bThere (?=There\b)/g,"").replace(/ (?:in|of) the (?:picture|image|photo)s?\b/gi,"").split(/(?<=[.!?])\s+/).filter(s=>{const k=s.toLowerCase().replace(/[^a-z]/g,"");if(!s||ONSCREEN.test(s)||/^The (image|picture|photo) is (very |quite |an abstract)?\s*(clear|bright|sharp|colou?rful|picture|image)?\.?$/i.test(s)||/\b(image|picture|photo) is (blurr|out of focus|dark)/i.test(s)||seen.has(k))return false;seen.add(k);return true}).slice(0,6).map(s=>cap(s.trim())).join(" ")}
export function adapt(text,names){
  let t=clean(text);if(!names||!names.length)return t;
  const all=names.length>1?names.slice(0,-1).join(", ")+" and "+names[names.length-1]:names[0],one=names[0],NP=new RegExp(`(?:\\b(a group of|a couple of|an?|the|one|two|three|four|several|some|many)\\s+|^)((?:(?!(?:of|in|on|and|is|are|with|the|other|next|to|at|by|near|from|there|an?|one|two|three|four|several|some|many)\\b)[a-z]+(?:-[a-z]+)?\\s+){0,3}?)(${NOUN}|${BEAST})\\b`,"gi");
  const many=/s$|men$|people|children|couple/i;let used=false;
  const out=[];for(let s of t.split(/(?<=[.!?])\s+/)){
    if(PEOPLE.test(s)||/^(He|She|They|His|Her|Their|It)\b|\b(he|she|him|his|her)\b/.test(s)){
      if(LOOKS.test(s)&&!/\b(walk|run|sit|stand|hold|look|danc|jump|danc|swim|rid|driv|play)/i.test(s))continue;
      if(/\bone of the\b|\bthe other\b/i.test(s)&&used)continue;
      s=s.replace(/,? ?\b(?:who (?:is|are) )?(?:wearing|dressed in) [^.,;]*?(?=(?: (?:is|are|stands?|sits?|walks?|runs?|holds?|looks?|holding|standing|sitting|walking|running|looking|while)\b)|[.,;]|$)/gi,"").replace(/\bwith (?:(?:long|short|dark|brown|black|blonde?|red|curly|grey|gray|white) )+(?:hair|beard)\b/gi,"");
      s=s.replace(NP,(m,a,mid,n)=>{const group=many.test(n);if(!group&&used&&/^(a|an|another)$/i.test(a||"")&&names.length<2)return m;used=true;if(group&&names.length===1&&a&&!/^(the|an?)$/i.test(a))return`${one} and ${/^(two|a couple of)$/i.test(a)?"a second person":"the others"}`;return group||names.length===1?all:/^(a|an|the|one)$/i.test(a||"")?one:all});
      s=s.replace(/^(He|She|It)\b/,one).replace(/^They\b/,all).replace(/^(His|Her)\b/,one+"'s").replace(/\b(his|her)\b/g,"their").replace(/\b(he|she)\b/g,one).replace(/\bhim\b/g,"them");
      if(names.length===1)s=s.replace(new RegExp(`(?<! and )\\b${esc(one)} are\\b`,"g"),one+" is")}
    s=s.replace(new RegExp(`^There (?:is|are) (${names.map(esc).join("|")})((?: and [^.,]*?)?) (?=[a-z]+ing\\b)`),(m,x,y)=>`${x}${y} ${y?"are":"is"} `);
    out.push(s)}
  return cap(out.join(" ").replace(/\s+([.,])/g,"$1").replace(/ {2,}/g," ").trim())}
const esc=s=>s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");

/* ---- characters ---- */
export const TRAITS=[["kind","What it is","a small 3D cartoon boy"],["face","Face","round face, big brown eyes"],["body","Body and proportions","short, large head, thin arms"],["clothing","Clothing","blue jacket, blue jeans"],["colours","Colours","blue, black, light brown skin"],["hair","Hair or fur","short black hair"],["features","Special marks","one missing tooth"],["accessories","Accessories","red school bag"]];
export const VIEWS={front:"front view",side:"side view",back:"back view",full:"full body",other:"another view",place:"place"};
export function identity(c,short){const p=TRAITS.map(([k])=>c[k]).filter(Boolean);if(!p.length)return`${c.name} looks exactly as in the reference image`;return short?`${c.name}: ${[c.kind,c.clothing,c.hair].filter(Boolean).join("; ")||p[0]}`:`${c.name}: ${p.map(x=>String(x).trim().replace(/[.;]+$/,"")).join("; ")}`}
/* Which pictures to attach: a front view of everybody first, then other views, then places. */
export function attach(chars,places,max){const L=[],by=v=>v==="front"?0:v==="full"?1:v==="side"?2:v==="back"?3:4;const S=chars.map(c=>[...(c.images||[])].sort((a,b)=>by(a.view)-by(b.view)));for(let r=0;r<4;r++)chars.forEach((c,i)=>{if(S[i][r])L.push({who:c.name,view:VIEWS[S[i][r].view]||"view",img:S[i][r].img})});const room=places.length?Math.max(1,max-1):max;return[...L.slice(0,room),...places.slice(0,1).map(p=>({who:"",view:"the place",img:p.img}))].slice(0,max).map((x,i)=>({...x,n:i+1}))}

/* ---- length: Flow only makes certain lengths, so each scene says what to make and what to keep ---- */
export function clips(dur,model,refs){const L=refs&&model.refLengths||model.lengths,max=L[L.length-1],n=Math.max(1,Math.ceil((dur-.0005)/max)),out=[];for(let i=0;i<n;i++){const a=dur*i/n,b=dur*(i+1)/n,d=b-a;out.push({from:a,to:b,make:L.find(x=>x>=d-.0005)||max,keep:d})}return out}

export function castOf(P,chars){return(P.cast||[]).map(id=>chars.find(c=>c.id===id)).filter(Boolean)}
export function aspect(P){const o=P.settings&&P.settings.aspect;return o&&o!=="auto"?o:P.meta.height>P.meta.width?"9:16":"16:9"}
/* An animated character in a live-action prompt would come out half real, so the character decides the style. */
export function style(P,cast=[]){if(P.settings&&P.settings.style)return P.settings.style;const k=cast.map(c=>c.kind||"").join(" ");if(/anime/i.test(k))return"anime";if(/\b2d\b/i.test(k))return"2D cartoon";if(/cartoon|animat|\b3d\b/i.test(k))return"3D animated film";if(P.scenes.filter(s=>/\b(animated|cartoon)\b/i.test(s.caption||"")).length>P.scenes.length*.3)return"3D animated film";
  const c={},V=P.scenes.map(s=>s.read&&s.read.style&&s.read.style[0]).filter(Boolean);for(const[k,v]of V)c[k]=(c[k]||0)+v;const top=Object.entries(c).sort((a,b)=>b[1]-a[1])[0];return top?top[0]:"as in the reference images"}
const AVOID="on-screen text, captions, subtitles, logos, watermarks, extra people, extra fingers, a changing face or changing clothes";
export function scenePrompts(P,s,chars){
  const M=MODELS[P.settings&&P.settings.model]||MODELS.omni,present=hasCharacter(s),cast=present?castOf(P,chars):[],names=cast.map(c=>c.name),places=(P.places||[]).filter(p=>p.img),refs=attach(cast,places,M.refs),g=k=>field(s,k),dur=s.end-s.start,parts=clips(dur,M,refs.length>0),veo=M===MODELS.veo;
  const say=k=>adapt(g(k),names),sent=[];
  return parts.map((c,i)=>{
    const L=[],add=(h,t)=>{t=end(cap(String(t||"").trim()));if(t)L.push(`${h}: ${t}`)};
    L.push(`One continuous ${sec(c.make).replace(/\.?0+$/,"")}-second shot with no scene cuts, ${style(P,castOf(P,chars))} style.`);
    if(refs.length)L.push("Reference images: "+refs.map(r=>r.who?`image ${r.n} is ${r.who}, ${r.view}`:`image ${r.n} is ${r.view}`).join("; ")+". Use them for how things look, not as the first frame.");
    if(cast.length)L.push(cast.map(x=>end(identity(x))).join(" ")+` Keep the same face, body proportions, clothes, colours and ${cast.length>1?"their":"its"} accessories in every frame.`);
    add("Scene",say("description"));add("Starting composition",names.length?g("composition").replace(/\b(one person|\d+ people|an? [a-z ]+?(?= (?:in|on) the))/i,names.join(" and ")):g("composition"));
    const who=names.length?names.join(" and "):"";if(present||s.edit&&s.edit.action)add("Action",(who&&!new RegExp(esc(names[0]),"i").test(g("action"))?who+": ":"")+say("action"));
    /* beats inside the clip, from the measured movement; the times start at 0 for each clip */
    const beats=[];for(const p of s.camera.phases||[]){if(p.end<=s.start+c.from||p.start>=s.start+c.to||(s.edit&&s.edit.camera!=null))continue;beats.push([Math.max(0,p.start-s.start-c.from),Math.min(c.keep,p.end-s.start-c.from),p.move])}
    if(beats.length>1)L.push("Timing: "+beats.map(b=>`[${b[0].toFixed(1)}-${b[1].toFixed(1)}s] ${b[2]}`).join("; ")+".");
    const ex=(s.see&&s.see.expressions||[]).filter(e=>e.t>=s.start+c.from-.01&&e.t<s.start+c.to);if(present&&g("expression"))add("Expression",(s.edit&&s.edit.expression!=null)||ex.length<2?g("expression"):ex.map((e,q)=>q?`at ${Math.max(0,e.t-s.start-c.from).toFixed(1)}s ${e.e}`:e.e).join(", then ")+(s.see.lips==="lips moving, as in talking"?", lips moving, as in talking":""));
    add("Camera",[g("size"),g("angle"),beats.length>1?"movement as timed above":g("camera")].filter(Boolean).join(", "));
    add("Place",g("place"));add("Light",g("light"));add("Colour",g("grade"));add("Visual effects",g("effects"));
    const fx=(s.sound&&s.sound.effects||[]).filter(e=>e.t>=s.start+c.from&&e.t<s.start+c.to),sp=s.sound&&s.sound.speech;
    add("Audio",[s.sound&&!s.sound.has&&!(s.edit&&s.edit.audio)?"natural background sound only":g("audio")||"natural background sound only",fx.length&&!(s.edit&&s.edit.audio!=null)?fx.map(e=>`${e.name} at about ${(e.t-s.start-c.from).toFixed(1)}s`).join(", "):"",s.line?"":sp?"no clear words":"no dialogue"].filter(Boolean).join("; "));if(s.line)L.push(`Dialogue: ${who||"The speaker"} says: "${s.line.trim()}"`);
    L.push(`Ending: ${i<parts.length-1?"hold the action so that the next clip can continue from the last frame":/dissolve|fade/.test(s.cutOut)?`movement continues to the last frame; the ${s.cutOut} is added in the edit`:"movement continues to the last frame, for a clean cut"}.`);
    L.push(veo?`Clean picture with only what is described: same face and clothes throughout, plain surfaces without any writing.`:`Do not add: ${AVOID}${P.settings&&P.settings.avoid?", "+P.settings.avoid.trim():""}.`);
    const id=parts.length>1?`${s.n}.${i+1}`:String(s.n);
    return{id,scene:s.n,part:i+1,parts:parts.length,model:M.name,make:c.make,keep:c.keep,from:s.start+c.from,to:s.start+c.to,refs:refs.map(({n,who,view})=>({n,who,view})),
      settings:`${M.name} · ${c.make} seconds · ${aspect(P)}${i?` · Frames: start from the last frame of clip ${s.n}.${i}`:refs.length?` · attach ${refs.length} image${refs.length>1?"s":""}`:""}`,trim:c.make-c.keep>.0005?`Keep the first ${sec(c.keep)} s (${Math.round(c.keep*1000)} ms) and cut the rest.`:"Use the full clip.",text:L.join("\n")}})}
export const allPrompts=(P,chars)=>P.scenes.flatMap(s=>scenePrompts(P,s,chars));

export function consistency(P,chars){const c=castOf(P,chars);if(!c.length)return"No character is chosen yet. Choose who replaces the people in the video, and these instructions fill in.";
  return c.map(x=>`${identity(x)}.`).join("\n")+`\n\nRules for every clip:\n- Attach the same reference images each time, in the same order.\n- Copy the character lines without changing a word.\n- Same face, body proportions, clothes, colours, hair or fur, marks and accessories in every clip.\n- Never mix in the look of the person in the original video.`+(c.length>1?`\n- ${c.map(x=>x.name).join(" and ")} always stay two different characters. Do not swap their clothes or faces.`:"")}
export function look(P,chars=[]){const S=P.scenes,m=f=>S.reduce((a,s)=>a+f(s)*(s.end-s.start),0)/Math.max(.001,S.reduce((a,s)=>a+s.end-s.start,0)),lum=m(s=>s.light.lum),w=m(s=>s.light.warm),sat=m(s=>s.light.sat),c={};for(const s of S)for(const x of s.colours||[])c[x.name]=(c[x.name]||0)+x.share*(s.end-s.start);const cols=Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,5).map(x=>x[0]),avg=(P.meta.duration/S.length);
  return`Style: ${style(P,castOf(P,chars))}.\nFrame: ${aspect(P)}.\nLight: ${lum<85?"mostly dark and low-key":lum>170?"mostly bright and high-key":"medium brightness"}.\nColour: ${w>18?"warm":w<-12?"cool":"neutral"}, ${sat>120?"vivid":sat<50?"muted":"natural"}; main colours ${cols.join(", ")||"not measured"}.\nPace: ${S.length} scenes, ${sec(avg)} s each on average (${avg<1.5?"very fast cutting":avg<3?"fast cutting":avg<6?"calm cutting":"long shots"}).`}
export function audio(P){const S=P.scenes,mu=[...new Set(S.map(s=>s.sound&&s.sound.music).filter(Boolean))].slice(0,3),sp=S.filter(s=>s.sound&&s.sound.speech).map(s=>s.n),fx=S.flatMap(s=>(s.sound&&s.sound.effects||[]).map(e=>`${clock(e.t)} ${e.name} (scene ${s.n}, time is an estimate)`)),hit=S.flatMap(s=>(s.sound&&s.sound.hits||[]).map(h=>clock(h.t)));
  if(!P.meta.audio&&!S.some(s=>s.sound&&s.sound.has))return"The video has no sound. Ask Flow for natural background sound, or for silence.";
  return`Music: ${mu.join("; ")||"none heard"}.\nTip: put one music track under the finished edit. Music that Flow makes changes from clip to clip.\nSpeech: ${sp.length?"heard in scenes "+sp.join(", "):"none heard"}.\nSound effects:\n${fx.length?fx.map(x=>"- "+x).join("\n"):"- none recognised"}\nSudden loud sounds, measured to 10 ms:\n${hit.length?hit.slice(0,40).map(x=>"- "+x).join("\n"):"- none"}`}
/* ---- the whole video in one prompt, for the Agent in Flow: 8-second clips on the video's own clock, joined in order ----
   A clip is a stretch of time, not a scene, so it can hold several timed shots, and a long shot goes on in the next clip.
   Flow's Agent and its credits: support.google.com/flow/answer/17093911 and /16526234, read on 29 December 2026. */
export const CLIP=8;
export function pieces(P){
  const M=MODELS[P.settings&&P.settings.model]||MODELS.omni,D=P.meta.duration,L=M.refLengths||M.lengths,max=L[L.length-1],out=[];let a=0;
  while(D-a>.0005){const left=D-a,all=left<=Math.max(CLIP,Math.min(max,CLIP+2))+.0005,keep=all?left:CLIP;out.push({n:out.length+1,from:a,to:a+keep,keep,make:all?L.find(x=>x>=left-.0005)||max:CLIP});a+=keep}
  for(const c of out){const shots=[];
    for(const s of P.scenes){const x=Math.max(s.start,c.from),y=Math.min(s.end,c.to);if(y-x<=.0005)continue;const q=shots[shots.length-1];
      /* a rest of under 0.3 s is too short for Flow, so its neighbour takes that time */
      if(q&&(y-x<.3||q.to-q.from<.3)){if(y-x>q.to-q.from){q.s=s;q.on=false}q.to=y}else shots.push({s,from:x,to:y,on:x>s.start+.0005})}
    c.shots=shots;c.goesOn=c.n>1&&!!shots.length&&shots[0].on}
  return out}
export function credits(P){const M=MODELS[P.settings&&P.settings.model]||MODELS.omni,C=pieces(P),t=C.reduce((a,c)=>a+c.make,0);return M===MODELS.veo?{hd:C.length*10}:{hd:t*3,low:t}}
/* Without a saved character, the owner attaches pictures in Flow, and the people get neutral names that point to them. */
export function people(P,chars){const c=castOf(P,chars);if(c.length)return c.map(x=>x.name);if(P.settings&&P.settings.own===false)return[];const S=P.scenes.filter(hasCharacter);return!S.length?[]:S.some(s=>s.see&&s.see.count>1)?["Character 1","Character 2"]:["Character 1"]}
function shotLine(P,c,x,names){
  const s=x.s,g=k=>field(s,k),ed=k=>s.edit&&s.edit[k]!=null,here=hasCharacter(s),who=!here?[]:names.length>1&&/^Character 1$/.test(names[0])&&!(s.see&&s.see.count>1)?names.slice(0,1):names,say=k=>adapt(g(k),who),t=v=>(v-c.from).toFixed(1);
  const moves=ed("camera")?[]:[...new Set((s.camera.phases||[]).filter(p=>p.end>x.from+.05&&p.start<x.to-.05).map(p=>p.move))],act=ed("action")||here&&!/^no character;|moves by itself$/.test(g("action"))?say("action"):"",fx=(s.sound&&s.sound.effects||[]).filter(e=>e.t>=x.from&&e.t<x.to).map(e=>`${e.name} at ${t(e.t)}s`);
  return[`[${t(x.from)}-${t(x.to)}s]`,x.on?"The same shot goes on.":"",end(cap([g("size"),g("angle"),moves.length?moves.join(", then "):g("camera")].filter(Boolean).join(", "))),end(say("description")),act?end(who.length&&!new RegExp(esc(who[0]),"i").test(act)?`${who.join(" and ")}: ${act[0].toLowerCase()+act.slice(1)}`:cap(act)):"",here&&g("expression")?"Expression: "+end(g("expression")):"",g("place")&&(ed("place")||!s.caption&&!g("description").includes(g("place")))?"Place: "+end(g("place")):"",g("light")?"Light: "+end(g("light")):"",ed("audio")?"Sound: "+end(g("audio")):fx.length?"Sound: "+end(fx.join(", ")):"",s.line&&s.line.trim()&&!x.on?`${who[0]||"The speaker"} says: "${s.line.trim()}"`:""].filter(Boolean).join(" ")}
const clipText=(P,c,names)=>[`CLIP ${c.n}: ${c.make} seconds${c.make-c.keep>.0005?` (only the first ${sec(c.keep)} s are used)`:""}`,c.n===1?"":c.goesOn?`Start from the last frame of clip ${c.n-1}, so that the shot goes on without a jump.`:"Start with a new shot, a clean cut.",...c.shots.map(x=>shotLine(P,c,x,names))].filter(Boolean).join("\n");
function common(P,chars,names){
  const M=MODELS[P.settings&&P.settings.model]||MODELS.omni,cast=castOf(P,chars),own=!cast.length&&names.length>0,refs=attach(cast,(P.places||[]).filter(p=>p.img),M.refs),o=["REFERENCE IMAGES"];
  if(refs.length)o.push(refs.map(r=>r.who?`Image ${r.n} is ${r.who}, ${r.view}`:`Image ${r.n} is ${r.view}`).join(". ")+".");
  else if(own)o.push(names.length>1?"I attached my reference images. The first person in them is Character 1, the second is Character 2. A picture without a person shows the place.":"I attached my reference images. The person or figure in them is Character 1. A picture without a person shows the place.");
  else if(cast.length)o.push("I attached reference images of "+names.join(" and ")+".");
  else o.push("If I attached images, they show how things must look.");
  o.push("Use the same images for every clip. They decide face, body, clothes and colours. They are not the first frame.");
  if(cast.length)o.push(...cast.map(x=>end(identity(x))));if(names.length)o.push(`${names.join(" and ")} must look the same in every clip: same face, body proportions, clothes, hair and accessories.`);
  const lk=look(P,chars).split("\n").filter(l=>/^(Light|Colour):/.test(l));
  o.push("","LOOK OF THE WHOLE VIDEO",`Style: ${own&&!(P.settings&&P.settings.style)?"the same style as my reference images":style(P,cast)}.`,...lk,"No background music inside the clips, only natural sound, because music would jump at every join.",`Do not add: ${AVOID}${P.settings&&P.settings.avoid?", "+P.settings.avoid.trim():""}.`);return o.join("\n")}
export function master(P,chars){
  const M=MODELS[P.settings&&P.settings.model]||MODELS.omni,C=pieces(P),names=people(P,chars),n=C.length,A=aspect(P);
  const top=n===1?`Make one ${A} video of ${C[0].make} seconds with ${M.name.replace(/ \(.*/,"")}. Follow the times below; they are seconds inside the clip.`:
   `Make one complete ${A} video of ${clock(P.meta.duration)} from ${n} clips that are joined in order. This message has everything you need.\n\nHOW TO WORK\n1. Make all ${n} clips below as separate videos, not as variations of one clip. Use ${M.name.replace(/ \(.*/,"")}, ${A}, one result for each clip, with the length written at the clip.\n2. Ask me one time to approve the credits for all ${n} clips, then make them one after another, from clip 1 to clip ${n}.\n3. Name them Clip 01 to Clip ${String(n).padStart(2,"0")}.\n4. The times in brackets are seconds inside that clip. A new time is a cut to a new shot in the same clip.\n5. When all are ready, put them in one scene in this order with plain cuts and no gaps. If you cannot do that, tell me when the last clip is ready.`;
  return[top,common(P,chars,names),n===1?"":"CLIPS",...C.map(c=>clipText(P,c,names))].filter(Boolean).join("\n\n")}
/* The same clips one at a time, for the normal prompt box, which makes one clip for each prompt. */
export function single(P,chars){const names=people(P,chars),k=common(P,chars,names);return pieces(P).map(c=>({n:c.n,from:c.from,to:c.to,make:c.make,keep:c.keep,goesOn:c.goesOn,text:`One ${aspect(P)} video of ${c.make} seconds.\n\n${k}\n\n${clipText(P,c,names)}`}))}

/* ---- files ---- */
const mark=x=>x?"frame time read from the file":"estimate";
export function timeline(P){return P.scenes.map(s=>({scene:s.n,place_group:s.place,start:clock(s.start),end:clock(s.end),start_ms:Math.round(s.start*1000),end_ms:Math.round(s.end*1000),duration_ms:Math.round(s.end*1000)-Math.round(s.start*1000),start_is:mark(s.startExact),end_is:mark(s.endExact),frames:s.frames,keyframes:s.keys.map(k=>({role:k.role,ms:Math.round(k.t*1000),time:clock(k.t),is:mark(k.exact)})),transition_in:s.cutIn,transition_out:s.cutOut,...Object.fromEntries(FIELDS.filter(f=>f[0]!=="transition").map(([k])=>[k,field(s,k)])),camera_steps:(s.camera.phases||[]).map(p=>({from_ms:Math.round(p.start*1000),to_ms:Math.round(p.end*1000),move:p.move})),sound_effects:(s.sound&&s.sound.effects||[]).map(e=>({about_ms:Math.round(e.t*1000),sound:e.name})),sudden_sounds_ms:(s.sound&&s.sound.hits||[]).map(h=>Math.round(h.t*1000)),changed_by_you:Object.keys(s.edit||{})}))}
export const NOTE="Scene times marked as frame times are the times of real frames in the file. Fades, dissolves, sound effect names, expressions, places and camera names are estimates made by free software. Every frame was measured for cuts and movement; faces, bodies and places were looked at on sample frames only, not on every millisecond.";
export function txt(P,chars){return[`${P.name}`,`Made with AI Reverse Engineering, Bubu Studio`,"",NOTE,"","===== FULL VIDEO PROMPT (one prompt for the Agent in Google Flow) =====",master(P,chars),"","===== CHARACTER CONSISTENCY =====",consistency(P,chars),"","===== GLOBAL STYLE =====",look(P,chars),"","===== SOUND =====",audio(P),"","===== SCENE PROMPTS (only if you want to make one scene alone) =====",...allPrompts(P,chars).flatMap(p=>["",`--- Clip ${p.id} | video ${clock(p.from)} to ${clock(p.to)} | ${Math.round(p.keep*1000)} ms ---`,`Flow settings: ${p.settings}`,p.trim,"",p.text])].join("\n")}
export function json(P,chars){const m=P.meta;return JSON.stringify({app:"Bubu Studio, AI Reverse Engineering",format:1,project:P.name,source:P.source||null,note:NOTE,video:{duration_ms:Math.round(m.duration*1000),width:m.width,height:m.height,frame_rate:m.fps?+m.fps.toFixed(3):null,variable_frame_rate:!!m.variable,frames_read:m.framesRead,codec:m.codec,sound:!!m.audio},characters:castOf(P,chars).map(c=>({name:c.name,...Object.fromEntries(TRAITS.map(([k])=>[k,c[k]||""])),views:(c.images||[]).map(i=>i.view)})),timeline:timeline(P),full_video_prompt:master(P,chars),full_video_clips:pieces(P).map(c=>({clip:c.n,from_ms:Math.round(c.from*1000),to_ms:Math.round(c.to*1000),make_seconds:c.make,starts_from_last_frame:c.goesOn,scenes:c.shots.map(x=>x.s.n)})),character_consistency:consistency(P,chars),global_style:look(P,chars),audio:audio(P),prompts:allPrompts(P,chars)},null,2)}
export function csv(P){const q=x=>`"${String(x??"").replace(/"/g,'""')}"`,H=["scene","start","end","duration_ms","start_is","end_is","keyframes","camera","action","expression","place","light","audio","transition_in","transition_out"];return"\ufeff"+[H.join(","),...timeline(P).map(r=>H.map(h=>q(h==="keyframes"?r.keyframes.map(k=>`${k.role} ${k.time}`).join("; "):r[h])).join(","))].join("\r\n")}
const h=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
export function brief(P,chars){
  const cast=castOf(P,chars),pr=allPrompts(P,chars),m=P.meta;
  return`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${h(P.name)}: production brief</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px 16px;color:#1d1d1f;background:#fff}h1,h2,h3{line-height:1.2}pre{white-space:pre-wrap;font:inherit;background:#f3f3f1;padding:14px;border-radius:10px;overflow-wrap:anywhere}.k{display:flex;gap:8px;flex-wrap:wrap}.k figure{margin:0;width:31%;min-width:96px}.k img{width:100%;border-radius:8px;display:block}figcaption{font-size:.8rem}dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 16px}dt{font-weight:600}dd{margin:0}section{break-inside:avoid;border-top:1px solid #ccc;padding-top:12px;margin-top:24px}</style><h1>${h(P.name)}</h1><p>${h(clock(m.duration))} · ${m.width}x${m.height}${m.fps?` · ${m.fps.toFixed(2)} frames per second`:""} · ${P.scenes.length} scenes</p><p>${h(NOTE)}</p>
${cast.length?`<h2>Characters</h2>${cast.map(c=>`<h3>${h(c.name)}</h3><p>${h(identity(c))}</p><div class="k">${(c.images||[]).map(i=>`<figure><img src="${i.img}" alt=""><figcaption>${h(VIEWS[i.view]||"")}</figcaption></figure>`).join("")}</div>`).join("")}`:""}
<h2>Look</h2><pre>${h(look(P,chars))}</pre><h2>Sound</h2><pre>${h(audio(P))}</pre><h2>Full video prompt</h2><pre>${h(master(P,chars))}</pre><h2>Character consistency</h2><pre>${h(consistency(P,chars))}</pre><h2>Scenes</h2>
${P.scenes.map(s=>`<section><h3>Scene ${s.n}: ${clock(s.start)} to ${clock(s.end)} (${Math.round((s.end-s.start)*1000)} ms)</h3><div class="k">${s.keys.map(k=>`<figure><img src="${k.img}" alt=""><figcaption>${h(k.role)} ${clock(k.t)}</figcaption></figure>`).join("")}</div><dl>${FIELDS.map(([k,l])=>field(s,k)?`<dt>${l}</dt><dd>${h(field(s,k))}</dd>`:"").join("")}</dl>${pr.filter(p=>p.scene===s.n).map(p=>`<p><strong>Clip ${p.id}</strong> · ${h(p.settings)}<br>${h(p.trim)}</p><pre>${h(p.text)}</pre>`).join("")}</section>`).join("")}</html>`}

/* ---- links ---- */
export function link(text){
  let u;try{u=new URL(String(text).trim())}catch(e){return{ok:false,why:"This is not a complete link. Copy the whole address, starting with https://"}}
  if(!/^https?:$/.test(u.protocol))return{ok:false,why:"Only links that start with https:// can be used."};
  const H=u.hostname.replace(/^(www|m|mobile|web|music)\./,""),p=u.pathname;let id;
  if(["youtube.com","youtu.be","youtube-nocookie.com"].includes(H)){id=H==="youtu.be"?p.slice(1).split("/")[0]:u.searchParams.get("v")||(p.match(/^\/(?:shorts|embed|live|v)\/([\w-]+)/)||[])[1];return/^[\w-]{11}$/.test(id||"")?{ok:true,site:"YouTube",id,url:`https://www.youtube.com/watch?v=${id}`,card:`https://www.youtube.com/oembed?format=json&url=${encodeURIComponent("https://www.youtube.com/watch?v="+id)}`}:{ok:false,site:"YouTube",why:"This YouTube link does not point to one video. Open the video and copy its link."}}
  if(H==="tiktok.com"||H.endsWith(".tiktok.com")){id=(p.match(/\/(?:video|photo)\/(\d+)/)||[])[1];const s=/^\/(t\/)?[\w-]+\/?$/.test(p)&&(H!=="tiktok.com"||p.startsWith("/t/"));return id||s?{ok:true,site:"TikTok",id:id||null,url:u.origin+p,card:id?`https://www.tiktok.com/oembed?url=${encodeURIComponent("https://www.tiktok.com"+p)}`:null}:{ok:false,site:"TikTok",why:"This TikTok link does not point to one video. Open the video, tap Share and copy its link."}}
  if(H==="instagram.com"){id=(p.match(/\/(?:p|reel|reels|tv)\/([\w-]+)/)||[])[1];return id?{ok:true,site:"Instagram",id,url:u.origin+p}:{ok:false,site:"Instagram",why:"This Instagram link does not point to one video. Open the reel and copy its link."}}
  if(H==="facebook.com"||H==="fb.watch"){const v=H==="fb.watch"?p.length>2:/\/(videos|reel|watch|share)\b/.test(p)||u.searchParams.has("v");return v?{ok:true,site:"Facebook",id:u.searchParams.get("v")||(p.match(/(\d{6,})/)||[])[1]||null,url:u.href}:{ok:false,site:"Facebook",why:"This Facebook link does not point to one video. Open the video and copy its link."}}
  return{ok:true,site:"file",url:u.href}}
