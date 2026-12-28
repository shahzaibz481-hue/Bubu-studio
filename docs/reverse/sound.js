/* Loudness, sudden sounds and tempo, measured from 16 kHz sound; and the sound notes of each scene. Pure functions. */
const R=16000,HOP=160; /* 10 ms */
export function measure(pcm){
  const n=Math.floor(pcm.length/HOP),e=new Float32Array(n),hf=new Float32Array(n);
  for(let i=0;i<n;i++){let s=0,d=0;for(let j=i*HOP;j<(i+1)*HOP;j++){s+=pcm[j]*pcm[j];const x=pcm[j]-(j?pcm[j-1]:0);d+=x*x}e[i]=Math.sqrt(s/HOP);hf[i]=Math.sqrt(d/HOP)}
  const db=e.map(x=>Math.max(-80,20*Math.log10(x+1e-9))),flux=new Float32Array(n);for(let i=2;i<n;i++)flux[i]=Math.max(0,20*Math.log10((hf[i]+1e-4)/((hf[i-1]+hf[i-2])/2+1e-4)));
  const hits=[];for(let i=3;i<n-1;i++){if(flux[i]<7||db[i]<-38)continue;let top=true;for(let k=-8;k<=8;k++)if(flux[i+k]>flux[i])top=false;const after=Math.max(...db.slice(i,i+6)),before=db.slice(Math.max(0,i-12),i-1).reduce((a,b)=>a+b,0)/Math.max(1,Math.min(11,i-1));if(top&&after-before>9)hits.push({t:i*HOP/R,db:after,up:after-before})}
  return{db,hits,flux,...tempo(flux)}}
function tempo(f){const n=f.length;if(n<600)return{bpm:null};const m=f.reduce((a,b)=>a+b,0)/n,x=f.map(v=>Math.min(v,20)-m);let best=0,at=0,z=0;for(let i=0;i<n;i++)z+=x[i]*x[i];
  for(let lag=33;lag<=100;lag++){let s=0;for(const k of[1,2]){let t=0;for(let i=0;i+lag*k<n;i++)t+=x[i]*Math.max(x[i+lag*k],x[i+lag*k-1],x[i+lag*k+1]||0);s+=t/k}s*=1-Math.abs(Math.log2(6000/lag/115))*.25;if(s>best){best=s;at=lag}}
  return{bpm:z&&best/z>.45?Math.round(6000/at):null}}
const SPEECH=/^(Speech|Male speech|Female speech|Child speech|Conversation|Narration|Babbling|Speech synthesizer|Whispering|Shout|Yell|Screaming|Children shouting)/,MUSIC=/music|musical instrument|song|singing|guitar|piano|drum|violin|orchestra|synth|bass|strum|keyboard|cello|flute|trumpet|brass|harp|choir|chant|techno|hip hop|jazz|rock|disco|percussion|cymbal|organ|bowed|plucked|jingle|soundtrack|snare|hi-hat|tabla|sitar|beatboxing|rapping|marimba|glockenspiel|accordion|harmonica|banjo|ukulele|mandolin|zither|saxophone|clarinet|timpani|wind instrument/i,EMPTY=/^(Silence|Inside|Outside|Sound effect|Noise|White noise|Pink noise|Static|Hum|Mains hum|Environmental noise|Echo|Reverberation|Field recording|Television|Radio|Single-lens|Sine wave|Chirp tone|Throbbing|Cacophony|Vibration)/;
const MOODS=/^(Happy|Sad|Tender|Exciting|Angry|Scary|Funny) music/;
/* H: rows of the sound model for the whole video; one row covers about a second, so its times are estimates. */
export function scene(M,H,a,b){
  if(!M)return{has:false,summary:"no sound in this video",speech:false,music:"",effects:[],hits:[],db:null};
  const i0=Math.floor(a*100),i1=Math.min(M.db.length,Math.ceil(b*100)),d=M.db.slice(i0,i1),p=d.reduce((s,x)=>s+10**(x/10),0)/Math.max(1,d.length),db=p?10*Math.log10(p):-80;
  if(db<-55)return{has:true,summary:"silent",speech:false,music:"",effects:[],hits:[],db};
  const rows=(H||[]).filter(r=>r.t<b-.1&&r.t+.975>a+.1),best={},n=rows.length||1;for(const r of rows)for(const[c,s]of r.c){const o=best[c]=best[c]||{s:0,max:0,t:r.t,k:0};o.s+=s;o.k++;if(s>o.max){o.max=s;o.t=r.t}}
  const has=(re,m)=>Object.entries(best).filter(([c,o])=>re.test(c)&&o.max>=m),sp=has(SPEECH,.3),mu=has(MUSIC,.25).sort((x,y)=>y[1].s-x[1].s);
  const kind=mu.map(x=>x[0]).filter(c=>!/^(Music|Musical instrument|Song|Background music|Theme music|Soundtrack music)$/.test(c)&&!MOODS.test(c)).slice(0,2),mood=mu.map(x=>x[0]).find(c=>MOODS.test(c));
  const music=mu.length?[mood?mood.replace(" music","").toLowerCase():"",kind.length?kind.join(" and ").toLowerCase():"","music"].filter(Boolean).join(" ").replace(/music music/,"music")+(M.bpm?`, about ${M.bpm} beats per minute`:""):"";
  const effects=Object.entries(best).filter(([c,o])=>!SPEECH.test(c)&&!MUSIC.test(c)&&!EMPTY.test(c)&&o.max>=.22).sort((x,y)=>y[1].max-x[1].max).slice(0,4).map(([c,o])=>({t:Math.max(a,Math.min(b,o.t+.49)),name:c.toLowerCase(),sure:o.max}));
  const hits=M.hits.filter(h=>h.t>=a&&h.t<b).sort((x,y)=>y.up-x.up).slice(0,4).sort((x,y)=>x.t-y.t).map(h=>({t:h.t,db:h.db}));
  const loud=db>-16?"loud":db>-28?"medium loudness":"quiet";
  return{has:true,db,speech:sp.length>0,voice:sp.length?(sp.find(x=>/Male|Female|Child/.test(x[0]))||["speech"])[0].replace(/,.*/,"").toLowerCase():"",music,effects,hits,summary:[sp.length?"someone is speaking":"",music,effects.map(e=>e.name).join(", ")].filter(Boolean).join("; ")+(sp.length||music||effects.length?` (${loud})`:`background sound (${loud})`)}}
