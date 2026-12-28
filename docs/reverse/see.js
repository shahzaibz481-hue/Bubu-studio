/* Faces, bodies, things and sounds, with Google's free MediaPipe models that run inside the browser. */
const base=new URL("./vendor/",import.meta.url).href;
let V=null,A=null;
export async function load(){
  if(V)return V;const m=await import("./vendor/mp/vision_bundle.js"),files={wasmLoaderPath:base+"mp/vision_wasm_internal.js",wasmBinaryPath:base+"mp/vision_wasm_internal.wasm"},o=f=>({baseOptions:{modelAssetPath:base+"models/"+f,delegate:"CPU"},runningMode:"IMAGE"});
  const face=await m.FaceLandmarker.createFromOptions(files,{...o("face_landmarker.task"),numFaces:3,outputFaceBlendshapes:true,outputFacialTransformationMatrixes:true});
  const pose=await m.PoseLandmarker.createFromOptions(files,{...o("pose_landmarker_lite.task"),numPoses:2});
  const thing=await m.ObjectDetector.createFromOptions(files,{...o("efficientdet_lite0.tflite"),maxResults:8,scoreThreshold:.42});
  return V={face,pose,thing}}
const box=P=>{let a=1,b=1,c=0,d=0;for(const p of P){a=Math.min(a,p.x);b=Math.min(b,p.y);c=Math.max(c,p.x);d=Math.max(d,p.y)}return{x:a,y:b,w:c-a,h:d-b}};
export function look(canvas){
  const f=V.face.detect(canvas),p=V.pose.detect(canvas),o=V.thing.detect(canvas);
  return{faces:f.faceLandmarks.map((l,i)=>{const b=Object.fromEntries((f.faceBlendshapes[i]||{categories:[]}).categories.map(c=>[c.categoryName,c.score])),m=(f.facialTransformationMatrixes[i]||{}).data;
      /* columns first: turn to the side and nod, in degrees */
      const yaw=m?Math.atan2(m[8],m[10])*57.3:0,pitch=m?Math.atan2(-m[9],Math.hypot(m[8],m[10]))*57.3:0;return{box:box(l),b,yaw,pitch}}),
    poses:p.landmarks.map(l=>({box:box(l.filter(q=>(q.visibility??1)>.5).concat(l.slice(0,1))),l:l.map(q=>[q.x,q.y,q.z,q.visibility??1])})),
    things:o.detections.map(d=>({name:d.categories[0].categoryName,s:d.categories[0].score,box:{x:d.boundingBox.originX/canvas.width,y:d.boundingBox.originY/canvas.height,w:d.boundingBox.width/canvas.width,h:d.boundingBox.height/canvas.height}}))}}

const avg=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:0,third=x=>x<.36?"left":x>.64?"right":"centre";
function mood(b){
  const g=k=>b[k]||0,two=k=>(g(k+"Left")+g(k+"Right"))/2,smile=two("mouthSmile"),open=g("jawOpen"),up=g("browInnerUp"),down=two("browDown"),wide=two("eyeWide"),frown=two("mouthFrown"),shut=two("eyeBlink"),sneer=two("noseSneer"),press=two("mouthPress");
  if(smile>.45&&open>.3)return"laughing, wide open smile";if(smile>.45)return"smiling";if(open>.35&&(up>.35||wide>.2))return"surprised, mouth open";if(frown>.3&&up>.3)return"sad or worried";if(down>.42&&(sneer>.15||press>.25||open>.25))return"angry, brows pulled down";if(down>.45)return"serious, focused";if(up>.5)return"raised brows, curious";if(smile>.22)return"slight smile";if(shut>.6)return"eyes closed or looking down";return"calm, neutral"}
/* A body in words. Points: 0 nose, 11/12 shoulders, 13/14 elbows, 15/16 wrists, 23/24 hips, 25/26 knees, 27/28 ankles */
function body(P){
  const n=P.length,out=[];if(!n)return out;const ok=(l,...i)=>i.every(k=>l[k][3]>.55),tall=l=>Math.abs((l[11][1]+l[12][1]-l[23][1]-l[24][1])/2)||.1;
  const share=f=>P.filter(p=>f(p.l)).length/n;
  if(share(l=>ok(l,23,24,25,26,27,28))>.4){const sit=share(l=>ok(l,23,25)&&Math.abs((l[25][1]+l[26][1]-l[23][1]-l[24][1])/2)<tall(l)*.45);out.push(sit>.5?"sitting or crouching":"standing")}
  const L=share(l=>ok(l,15,11)&&l[15][1]<l[11][1]-.02),R=share(l=>ok(l,16,12)&&l[16][1]<l[12][1]-.02);if(L>.4&&R>.4)out.push("both arms raised");else if(L>.4)out.push("left arm raised");else if(R>.4)out.push("right arm raised");
  if(share(l=>ok(l,11,12)&&Math.abs(l[11][0]-l[12][0])<tall(l)*.32)>.5)out.push("seen from the side");else if(share(l=>ok(l,11,12)&&l[11][0]<l[12][0])>.6)out.push("seen from behind");
  if(share(l=>ok(l,13,14,15,16)&&l[15][0]<l[16][0]&&Math.abs(l[15][1]-l[16][1])<tall(l)*.35)>.5)out.push("arms crossed");
  if(n>3){const w=P.map(p=>p.l).filter(l=>ok(l,27,28,25,26));if(w.length>3){let f=0,s=0;for(const l of w){const d=(l[27][0]-l[28][0])/tall(l)+(l[25][1]-l[26][1])/tall(l),q=Math.abs(d)<.12?0:Math.sign(d);if(q&&q!==s){if(s)f++;s=q}}if(f>=2)out.push("stepping, legs moving as in walking")}
    const hand=i=>{let t=0;for(let k=1;k<n;k++)t+=Math.hypot(P[k].l[i][0]-P[k-1].l[i][0],P[k].l[i][1]-P[k-1].l[i][1])/tall(P[k].l);return t/(n-1)};if(Math.max(share(l=>ok(l,15))>.5?hand(15):0,share(l=>ok(l,16))>.5?hand(16):0)>.45)out.push("hands moving, gesturing")}
  return out}
/* What the samples of one scene show together. T: [{t,...look()}] */
export function people(T,secs,cam){
  const n=T.length||1,F=T.filter(x=>x.faces.length),P=T.filter(x=>x.poses.length),big=a=>a.reduce((x,y)=>x.box.w*x.box.h>y.box.w*y.box.h?x:y);
  const face=F.map(x=>({t:x.t,...big(x.faces)})),pose=P.map(x=>({t:x.t,...big(x.poses)}));
  const names={};for(const x of T){const c={};for(const o of x.things)c[o.name]=(c[o.name]||0)+1;for(const k in c){(names[k]=names[k]||[]).push(c[k])}}
  const things=Object.entries(names).filter(([k,a])=>a.length/n>=(k==="person"?.34:.5)).map(([k,a])=>({name:k,count:Math.round(avg(a)),share:a.length/n})).sort((a,b)=>b.share-a.share).slice(0,6);
  const person=things.find(o=>o.name==="person"),count=Math.max(person?person.count:0,F.length/n>.3?Math.round(avg(F.map(x=>x.faces.length))):0,P.length/n>.4&&(F.length||T.some(x=>x.things.some(o=>o.name==="person")))?1:0);
  /* the main subject: a person when there is one, else the largest living thing, else the largest thing */
  const alive=["person","dog","cat","bird","horse","cow","sheep","elephant","bear","zebra","giraffe","teddy bear"],pick=count?"person":(things.find(o=>alive.includes(o.name))||things[0]||{}).name;
  let track=T.map(x=>{const q=x.things.filter(o=>o.name===pick);const b=q.length?big(q).box:pick==="person"&&x.poses.length?big(x.poses).box:pick==="person"&&x.faces.length?big(x.faces).box:null;return b&&{t:x.t,...b,cx:b.x+b.w/2}}).filter(Boolean);
  const out={count,things,subject:pick||null,faceShare:F.length/n,box:null,position:"",path:"",size:"",expression:"",expressions:[],lips:"",body:count?body(pose):[],head:"",sure:0};
  if(track.length){const q=Math.max(1,track.length>>2),a=track.slice(0,q),b=track.slice(-q),x0=avg(a.map(p=>p.cx)),x1=avg(b.map(p=>p.cx)),h0=avg(a.map(p=>p.h)),h1=avg(b.map(p=>p.h));
    out.box={x:avg(track.map(p=>p.x)),y:avg(track.map(p=>p.y)),w:avg(track.map(p=>p.w)),h:avg(track.map(p=>p.h))};out.sure=track.length/n;const s0=third(x0),s1=third(x1);out.position=s0==="centre"?"in the centre of the frame":`on the ${s0} of the frame`;out.sizeShare=out.box.h;
    const m=[];if(track.length>=3){if(Math.abs(x1-x0)>.14)m.push(`moves from ${s0===s1?(x1>x0?"left to right":"right to left"):`the ${s0} to the ${s1}`} of the frame`);if(h1>h0*1.3&&h1<.97)m.push("gets larger in the frame");else if(h1<h0*.75)m.push("gets smaller in the frame")}
    /* the camera travels but the subject stays where it is in the picture */
    if(cam&&cam.known&&Math.hypot(cam.px,cam.py)>.12&&Math.abs(x1-x0)<.12&&out.sure>.6&&track.length>=3)out.follow=true;out.path=m.join(" and ")}
  if(face.length){
    const h=avg(face.map(f=>f.box.h));out.size=h>.62?"extreme close-up":h>.34?"close-up":h>.19?"medium close-up":h>.11?"medium shot":h>.06?"medium wide shot":"wide shot";
    const E=[];for(const f of face){const e=mood(f.b),l=E[E.length-1];if(l&&l.e===e)l.n++;else E.push({t:f.t,e,n:1})}const L=E.filter(e=>e.n>1||E.length===1||face.length<5);out.expressions=(L.length?L:E.slice(0,1)).filter((e,i,a)=>!i||a[i-1].e!==e.e).slice(0,4).map(e=>({t:e.t,e:e.e}));out.expression=[...new Set(out.expressions.map(e=>e.e))].join(", then ");
    const j=face.map(f=>f.b.jawOpen||0),mv=j.length>2?Math.sqrt(avg(j.map(v=>(v-avg(j))**2))):0;out.lips=mv>.07?"lips moving, as in talking":avg(j)>.3?"mouth open":"mouth mostly still";out.lipMove=mv;
    const y=avg(face.map(f=>f.yaw)),y0=face[0].yaw,y1=face[face.length-1].yaw;out.head=Math.abs(y1-y0)>24&&face.length>2?`turns the head to the ${y1>y0?"right":"left"} of the frame`:Math.abs(y)>28?`head turned to the ${y>0?"right":"left"} of the frame`:"facing the camera";out.faceBox=big(face.map(f=>({box:f.box}))).box
  }else if(out.box&&count){const full=pose.length&&pose.filter(p=>p.l[27][3]>.5||p.l[28][3]>.5).length/pose.length>.5,h=out.box.h;out.size=full?(h>.75?"full shot":h>.35?"wide shot":"extreme wide shot"):h>.85?"medium shot":h>.4?"wide shot":"extreme wide shot"}
  else if(out.box&&pick){const h=Math.max(out.box.h,out.box.w);out.size=h>.8?"close-up":h>.4?"medium shot":"wide shot"}
  return out}

/* ---- sound ---- */
export async function loadSound(){if(A)return A;const m=await import("./vendor/mp/audio_bundle.js");return A=await m.AudioClassifier.createFromOptions({wasmLoaderPath:base+"mp/audio_wasm_internal.js",wasmBinaryPath:base+"mp/audio_wasm_internal.wasm"},{baseOptions:{modelAssetPath:base+"models/yamnet.tflite"},maxResults:6,scoreThreshold:.12})}
export async function hear(pcm,on,stop){
  const out=[],R=16000,step=R*8;for(let p=0;p<pcm.length;p+=step){if(stop&&stop.on)throw new DOMException("Stopped","AbortError");const part=pcm.slice(p,p+step);if(part.length<R*.3)break;for(const r of A.classify(part,R))out.push({t:p/R+(r.timestampMs||0)/1000,c:r.classifications[0].categories.map(c=>[c.categoryName,c.score])});on(Math.min(1,p/pcm.length));await new Promise(r=>setTimeout(r))}
  return out}
