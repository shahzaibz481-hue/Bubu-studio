/* Opens a video on this device, reads every frame and turns the measurements into scenes. Nothing is uploaded. */
import{features,change,histDist,boundaries,motion,camera,light,palette,sharp}from"./measure.js";
import{Input,BlobSource,ALL_FORMATS,CanvasSink,AudioBufferSink}from"./vendor/mediabunny.min.js";
export const ms=t=>Math.round(t*1000);
const wait=()=>new Promise(r=>setTimeout(r)),even=x=>Math.max(2,Math.round(x/2)*2);
export class VideoError extends Error{}

export async function open(blob){
  let input=null,v=null,a=null,ok=false,meta=null;
  try{
    input=new Input({source:new BlobSource(blob),formats:ALL_FORMATS});v=await input.getPrimaryVideoTrack();a=await input.getPrimaryAudioTrack().catch(()=>null);
    if(v){const st=await v.computePacketStats(),w=await v.getDisplayWidth(),h=await v.getDisplayHeight(),first=await v.getFirstTimestamp(),end=await v.computeDuration(),all=await input.computeDuration();
      ok=typeof VideoDecoder!=="undefined"&&await v.canDecode();
      meta={duration:Math.max(end,first),fileDuration:all,first,width:w,height:h,fps:st.averagePacketRate,frames:st.packetCount,codec:await v.getCodec()||"unknown",audioCodec:a?await a.getCodec():null,audio:!!a}}
  }catch(e){if(!v)input=null}
  if(!ok){ /* the browser's own player as a second way */
    const el=document.createElement("video");el.muted=true;el.playsInline=true;el.preload="auto";const url=URL.createObjectURL(blob);el.src=url;
    const good=await new Promise(r=>{el.onloadeddata=()=>r(true);el.onerror=()=>r(false);setTimeout(()=>r(false),20000)});
    if(!good||!el.videoWidth){URL.revokeObjectURL(url);throw new VideoError(meta?`This browser cannot play this video's format (${meta.codec}). Open the studio in Chrome on a computer, or save the video as a normal MP4 and upload it again.`:"This file is not a video that the browser can read. Please upload an MP4, MOV or WebM file.")}
    meta=meta||{duration:el.duration,fileDuration:el.duration,first:0,width:el.videoWidth,height:el.videoHeight,fps:0,frames:0,codec:"unknown",audioCodec:null,audio:null};meta.fallback=true;
    return{blob,meta,el,url,input,audio:a}}
  return{blob,meta,input,video:v,audio:a}}
export function close(S){try{if(S.url)URL.revokeObjectURL(S.url);if(S.input&&S.input.dispose)S.input.dispose()}catch(e){}}

/* Pictures at given times. The time that comes back is the frame's own, read from the file. */
async function*pictures(S,times,width){
  const w=even(Math.min(width,S.meta.width)),h=even(w*S.meta.height/S.meta.width);
  if(S.video){const sink=new CanvasSink(S.video,{width:w,height:h,fit:"fill",poolSize:2});let i=0;for await(const c of sink.canvasesAtTimestamps(times)){const want=times[i++];if(c)yield{want,t:c.timestamp,canvas:c.canvas}}return}
  const c=document.createElement("canvas");c.width=w;c.height=h;const x=c.getContext("2d",{willReadFrequently:true});for(const want of times){yield{want,t:await seek(S.el,want),canvas:(x.drawImage(S.el,0,0,w,h),c)}}}
function seek(el,t){return new Promise(r=>{let got=null,done=false;const end=()=>{if(!done){done=true;r(got??el.currentTime)}};if(el.requestVideoFrameCallback)el.requestVideoFrameCallback((n,m)=>{got=m.mediaTime;end()});el.onseeked=()=>setTimeout(end,el.requestVideoFrameCallback?120:0);el.currentTime=Math.min(t,Math.max(0,el.duration-.01));setTimeout(end,4000)})}
async function*frames(S,width){
  if(S.video){const w=even(Math.min(width,S.meta.width)),sink=new CanvasSink(S.video,{width:w,height:even(w*S.meta.height/S.meta.width),fit:"fill",poolSize:2});for await(const c of sink.canvases())yield{t:c.timestamp,d:c.duration,canvas:c.canvas};return}
  const step=1/12,n=Math.min(6000,Math.floor(S.meta.duration/step)),T=Array.from({length:n},(_,i)=>i*step);let last=-1;for await(const p of pictures(S,T,width)){if(p.t<=last)continue;last=p.t;yield{t:p.t,d:step,canvas:p.canvas}}}

/* Every frame once: cuts and camera movement. */
export async function scan(S,opt,on,stop){
  const{meta}=S,port=meta.height>meta.width,w=port?90:160,h=Math.max(40,Math.min(200,Math.round(w*meta.height/meta.width))),c=document.createElement("canvas");c.width=w;c.height=h;
  const x=c.getContext("2d",{willReadFrequently:true});x.imageSmoothingQuality="medium";const F=[],M=[];let prev=null,key=null,tick=performance.now();
  for await(const f of frames(S,port?270:480)){
    if(stop&&stop.on)throw new DOMException("Stopped","AbortError");
    x.drawImage(f.canvas,0,0,w,h);const q=features(x.getImageData(0,0,w,h).data,w,h);
    F.push({t:f.t,d:f.d,score:prev?change(prev,q):0,lum:q.lum,con:q.con,sat:q.sat,warm:q.warm,side:q.side,hist:q.hist,tiny:q.tiny});
    if(!key)key={t:f.t,g:q.g,i:F.length-1};else if(f.t-key.t>=.115){M.push({t0:key.t,t1:f.t,i0:key.i,i1:F.length-1,...motion(key.g,q.g,w,h)});key={t:f.t,g:q.g,i:F.length-1}}
    prev=q;if(performance.now()-tick>40){on(Math.min(1,f.t/meta.duration),F.length);await wait();tick=performance.now()}}
  if(!F.length)throw new VideoError("No picture could be read from this video.");
  const last=F[F.length-1];meta.framesRead=F.length;meta.lastFrame=last.t;
  /* steady: every frame lasts equally long. Phones often record with changing frame times. */
  const gaps=F.slice(1).map((f,i)=>f.t-F[i].t).sort((a,b)=>a-b),mid=gaps[gaps.length>>1]||0;meta.variable=gaps.length>4&&gaps[Math.floor(gaps.length*.95)]-gaps[Math.floor(gaps.length*.05)]>mid*.35;if(!meta.fps&&mid)meta.fps=meta.fallback?0:1/mid;
  return{F,M,w,h}}

/* Cut points become scenes. Rebuilds quickly when only the sensitivity changes, without reading the video again. */
export function split(meta,{F,M},opt){
  const B=boundaries(F,opt),end=Math.max(meta.duration,F[F.length-1].t+(F[F.length-1].d||0)),out=[],edge=[{i:0,exact:!meta.fallback,kind:"start of the video"},...B];
  for(let q=0;q<edge.length;q++){
    const a=edge[q],b=edge[q+1],i0=a.i,i1=(b?b.i:F.length)-1,t0=q?F[i0].t:Math.max(0,F[0].t),t1=b?F[b.i].t:end;if(i1<i0)continue;
    const clean0=a.to?Math.min(a.to,i1):i0,clean1=b&&b.from!=null?Math.max(b.from,clean0):i1,m=M.filter(x=>x.i0>=clean0&&x.i1<=clean1),rows=F.slice(clean0,clean1+1);
    const cam=camera(m,t0,t1),n=clean1-clean0,own=m.filter(x=>x.ok&&x.own>.06),K=t=>({t,exact:!meta.fallback}),keys=[{...K(F[clean0].t),role:"start"},{...K(F[clean0+(n>>1)].t),role:"middle"},{...K(F[clean1].t),role:"end"}];
    if(t1-t0>4&&own.length){const p=own.reduce((x,y)=>Math.hypot(x.ou,x.ov)>Math.hypot(y.ou,y.ov)?x:y);if(!keys.some(k=>Math.abs(k.t-p.t1)<.5))keys.push({...K(p.t1),role:"most movement"})}
    keys.sort((x,y)=>x.t-y.t);const uniq=keys.filter((k,i)=>!i||k.t>keys[i-1].t);
    out.push({n:out.length+1,start:t0,end:t1,startExact:!!a.exact&&!meta.fallback,endExact:b?!!b.exact&&!meta.fallback:!meta.fallback,cutIn:a.kind,cutOut:b?b.kind:"end of the video",frames:i1-i0+1,keys:uniq,camera:cam,light:light(rows),
      hist:rows[n>>1].hist,own:own.length?{share:own.reduce((s,x)=>s+x.own,0)/own.length,part:own.length/Math.max(1,m.length),x0:own[0].ox,x1:own[own.length-1].ox,dx:own.reduce((s,x)=>s+x.ou,0),dy:own.reduce((s,x)=>s+x.ov,0)}:null})}
  /* scenes that look alike were probably filmed in the same place */
  const places=[];for(const s of out){const p=places.find(p=>histDist(p.h,s.hist)<.34);if(p)s.place=p.id;else{s.place=String.fromCharCode(65+places.length%26)+(places.length>25?Math.floor(places.length/26):"");places.push({id:s.place,h:s.hist})}delete s.hist}
  return out}

/* Saved pictures of each scene, with sharpness and colours. */
export async function keyframes(S,scenes,on,stop){
  const all=scenes.flatMap(s=>s.keys.map(k=>({s,k}))).sort((a,b)=>a.k.t-b.k.t);let i=0;const c=document.createElement("canvas"),x=c.getContext("2d",{willReadFrequently:true});
  for await(const p of pictures(S,all.map(a=>a.k.t+1e-4),S.meta.height>S.meta.width?400:640)){
    if(stop&&stop.on)throw new DOMException("Stopped","AbortError");
    const o=all[i++];if(!o)break;o.k.t=p.t;c.width=p.canvas.width;c.height=p.canvas.height;x.drawImage(p.canvas,0,0);o.k.img=c.toDataURL("image/jpeg",.8);
    const d=x.getImageData(0,0,c.width,c.height),g=new Uint8Array(c.width*c.height);for(let a=0,b=0;a<g.length;a++,b+=4)g[a]=.299*d.data[b]+.587*d.data[b+1]+.114*d.data[b+2];o.k.g={g,w:c.width,h:c.height};if(o.k.role==="middle"||!o.s.colours)o.s.colours=palette(d.data);
    on(i/all.length);await wait()}
  for(const s of scenes)s.keys=s.keys.filter(k=>k.img)}
export function focus(s,box){const k=s.keys.find(k=>k.role==="middle")||s.keys[0];const A=s.keys.filter(k=>k.g).map(k=>sharp(k.g.g,k.g.w,k.g.h,box));const m=k&&k.g?sharp(k.g.g,k.g.w,k.g.h,box):null;const top=Math.max(0,...A.map(a=>a.all)),low=Math.min(1e9,...A.map(a=>a.all));for(const q of s.keys)delete q.g;
  return{depth:m&&box&&m.out>0&&box.w*box.h<.6&&m.in>m.out*2.6?"shallow depth of field, blurred background":"deep focus, background also sharp",sure:box?.5:.3,blur:top>0&&low<top*.45&&s.camera.phases.some(p=>/fast/.test(p.move))}}

/* Sample pictures for the models: at least three per scene, at most `most` in all. */
export async function samples(S,scenes,most,each,on,stop){
  const total=scenes.reduce((a,s)=>a+s.end-s.start,0),T=[];for(const s of scenes){const d=s.end-s.start,n=Math.max(3,Math.min(40,Math.round(Math.min(d*4,most*d/total))));for(let i=0;i<n;i++)T.push({s,t:s.start+d*(i+.5)/n})}
  let i=0;for await(const p of pictures(S,T.map(x=>x.t),S.meta.height>S.meta.width?400:640)){if(stop&&stop.on)throw new DOMException("Stopped","AbortError");const o=T[i++];if(!o)break;each(o.s,p);on(i/T.length);await wait()}}

/* One channel of sound at 16 kHz. */
export async function sound(S,on,stop){
  const RATE=16000;let buf=[],len=0;
  const add=(ch,rate)=>{const r=rate/RATE,n=Math.floor(ch[0].length/r),o=new Float32Array(n);for(let i=0;i<n;i++){const a=Math.floor(i*r),b=Math.max(a+1,Math.floor((i+1)*r));let t=0;for(const c of ch)for(let j=a;j<b;j++)t+=c[j];o[i]=t/(b-a)/ch.length}return o};
  if(S.input&&S.audio&&await S.audio.canDecode().catch(()=>false)){
    const sink=new AudioBufferSink(S.audio),out=new Float32Array(Math.ceil((S.meta.fileDuration+1)*RATE));
    for await(const{buffer,timestamp}of sink.buffers()){if(stop&&stop.on)throw new DOMException("Stopped","AbortError");const ch=[];for(let i=0;i<buffer.numberOfChannels;i++)ch.push(buffer.getChannelData(i));const o=add(ch,buffer.sampleRate),p=Math.round(timestamp*RATE);if(p>=0&&p<out.length)out.set(o.subarray(0,out.length-p),p);len=Math.max(len,p+o.length);if((buf.length&63)===0)on(Math.min(1,timestamp/S.meta.fileDuration));buf.length++}
    return len>0?out.subarray(0,Math.min(len,out.length)):null}
  if(S.meta.audio===false)return null;
  try{const ctx=new OfflineAudioContext(1,RATE,RATE),b=await ctx.decodeAudioData(await S.blob.arrayBuffer()),ch=[];for(let i=0;i<b.numberOfChannels;i++)ch.push(b.getChannelData(i));return add(ch,b.sampleRate)}catch(e){return null}}
