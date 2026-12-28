/* Measurements on small frames: cuts, fades, dissolves, camera movement, light and colour. Pure functions, no page and no
   network, so the test suite runs the same code. Frames are RGBA at SMALL size; tiny is a grey copy used for dissolves. */
export const TINY=[64,36],BINS=8*4*4;

/* One frame: HSV planes on OpenCV's scale (H 0-179), a colour histogram, grey copies and light numbers. */
export function features(px,w,h){
  const n=w*h,H=new Uint8Array(n),S=new Uint8Array(n),V=new Uint8Array(n),g=new Uint8Array(n),hist=new Float32Array(BINS);
  let lum=0,sat=0,warm=0,l2=0,left=0;
  for(let i=0,j=0;i<n;i++,j+=4){
    const r=px[j],G=px[j+1],b=px[j+2],mx=Math.max(r,G,b),mn=Math.min(r,G,b),d=mx-mn;
    let hh=0;if(d){hh=mx===r?(G-b)/d:mx===G?2+(b-r)/d:4+(r-G)/d;if(hh<0)hh+=6}
    const s=mx?d*255/mx:0,y=.299*r+.587*G+.114*b;
    H[i]=hh*30;S[i]=s;V[i]=mx;g[i]=y;
    /* grey pixels have no real hue: they all share the first hue bin */
    hist[(s<30||mx<24?0:Math.min(7,H[i]>>4)%8)*16+(S[i]>>6)*4+(mx>>6)]+=1/n;
    lum+=y;l2+=y*y;sat+=s;warm+=r-b;if(i%w<w/2)left+=y}
  lum/=n;
  const tiny=new Uint8Array(TINY[0]*TINY[1]);
  for(let y=0,k=0;y<TINY[1];y++){const y0=y*h/TINY[1]|0,y1=Math.max(y0+1,(y+1)*h/TINY[1]|0);
    for(let x=0;x<TINY[0];x++,k++){const x0=x*w/TINY[0]|0,x1=Math.max(x0+1,(x+1)*w/TINY[0]|0);let t=0,c=0;for(let a=y0;a<y1;a++)for(let b=x0;b<x1;b++){t+=g[a*w+b];c++}tiny[k]=t/c}}
  return{H,S,V,g,hist,tiny,lum,sat:sat/n,warm:warm/n,con:Math.sqrt(Math.max(0,l2/n-lum*lum)),side:lum?(left/(n/2)-lum)/lum:0}}

/* How different two frames are, as PySceneDetect's ContentDetector counts it: mean change of hue, saturation, brightness. */
export function change(a,b){let h=0,s=0,v=0;const n=a.H.length;for(let i=0;i<n;i++){h+=Math.abs(a.H[i]-b.H[i]);s+=Math.abs(a.S[i]-b.S[i]);v+=Math.abs(a.V[i]-b.V[i])}return(h+s+v)/n/3}
export function histDist(a,b){let m=0;for(let i=0;i<a.length;i++)m+=Math.min(a[i],b[i]);return 1-m}
const apart=(a,b)=>{let t=0;for(let i=0;i<a.length;i++)t+=Math.abs(a[i]-b[i]);return t/a.length};
/* Distance of m from the nearest mix of a and b, against the distance between a and b: near 0 for a dissolve. */
function mix(a,m,b){let num=0,den=0;for(let i=0;i<a.length;i++){const d=b[i]-a[i];num+=(m[i]-a[i])*d;den+=d*d}if(!den)return{k:0,r:1};const k=num/den;let e=0;for(let i=0;i<a.length;i++){const x=m[i]-(a[i]+k*(b[i]-a[i]));e+=x*x}return{k,r:Math.sqrt(e/den)}}

/* F: one row per decoded frame {t,score,lum,con,hist,tiny}. Returns the first frame of every shot.
   exact:true means the new shot starts on that very frame; exact:false is the middle of a gradual change. */
export function boundaries(F,opt={}){
  const k=opt.sensitivity||1,minGap=opt.minShot||.2,n=F.length,out=[];
  if(n<3)return out;
  const near=i=>{let t=0,c=0;for(let j=i-3;j<=i+3;j++)if(j!==i&&j>0&&j<n){t+=F[j].score;c++}return c?t/c:0};
  const black=f=>f.lum<14&&f.con<9,white=f=>f.lum>241&&f.con<9;
  /* fades: a run of black or white frames with picture on both sides */
  const fade=[];
  for(let i=0;i<n;i++){const is=black(F[i])?black:white(F[i])?white:null;if(!is)continue;let j=i;while(j+1<n&&is(F[j+1]))j++;
    if(i>0&&j<n-1){
      let a=i,b=j;while(a>0&&i-a<60&&Math.abs(F[a].lum-F[a-1].lum)>.8&&Math.abs(F[a].lum-F[a-1].lum)<45)a--;while(b<n-1&&b-j<60&&Math.abs(F[b+1].lum-F[b].lum)>.8&&Math.abs(F[b+1].lum-F[b].lum)<45)b++;
      const soft=i-a>2||b-j>2;
      if(soft||F[j].t-F[i].t>=minGap)fade.push({i:soft?(i+j+1)>>1:j+1,from:a,to:b,exact:!soft,kind:is===black?"fade through black":"fade through white"});
      else if(histDist(F[i-1].hist,F[j+1].hist)>.35)fade.push({i:j+1,from:i,to:j+1,exact:true,kind:is===black?"cut on a black frame":"white flash cut"});
      else fade.push({i:-1,from:i,to:j+1})}
    i=j}
  const inFade=i=>fade.some(f=>i>=f.from&&i<=f.to+1);
  /* hard cuts */
  const hard=[];
  for(let i=1;i<n;i++){if(inFade(i))continue;const s=F[i].score,m=near(i),hd=histDist(F[i-1].hist,F[i].hist);
    if((s>=26/k&&s>=m*2.2+2)||(s>=11/k&&s>=m*4.5+2&&hd>.22/k)||(s>=7/k&&s>=m*7+2&&hd>.4/k))hard.push(i)}
  /* a flash or a single damaged frame: the picture before and after is the same */
  const keep=[];for(let q=0;q<hard.length;q++){const i=hard[q],nx=hard[q+1];if(nx&&F[nx].t-F[i].t<minGap&&histDist(F[i-1].hist,F[nx].hist)<.2&&apart(F[i-1].tiny,F[nx].tiny)<18){q++;continue}keep.push(i)}
  for(const i of keep)out.push({i,exact:true,kind:"hard cut"});
  for(const f of fade)if(f.i>0)out.push(f);
  /* dissolves: the middle frame is a blend of the picture before and the picture after */
  /* a picture that comes up from the dark at the start, or goes dark at the end, is not a change of scene */
  const dawn=(a,b)=>(F[0].lum<60&&F[a].t-F[0].t<.8&&F[b].lum>F[a].lum+8&&F[b].lum>F[0].lum+20)||(F[n-1].lum<60&&F[n-1].t-F[b].t<.8&&F[a].lum>F[b].lum+8&&F[a].lum>F[n-1].lum+20);
  const isCut=new Uint8Array(n+1);for(const b of out)for(let x=Math.max(0,(b.from??b.i));x<=Math.min(n-1,(b.to??b.i));x++)isCut[x]=1;
  const dt=(F[n-1].t-F[0].t)/(n-1)||.04,cand=[];
  for(const span of[.35,.6,1,1.6]){const half=Math.max(3,Math.round(span/dt/2)),step=Math.max(1,half>>2);
    for(let c=half;c<n-half;c+=step){const a=c-half,b=c+half;let cut=false;for(let x=a+1;x<=b;x++)if(isCut[x]){cut=true;break}if(cut)continue;
      const d=apart(F[a].tiny,F[b].tiny);if(d<14/k)continue;const q=half>>1,m=mix(F[a].tiny,F[c].tiny,F[b].tiny),m1=mix(F[a].tiny,F[c-q].tiny,F[b].tiny),m2=mix(F[a].tiny,F[c+q].tiny,F[b].tiny);
      if(m.r<.3&&m1.r<.3&&m2.r<.3&&m1.k<m.k&&m.k<m2.k&&m.k>.25&&m.k<.75&&histDist(F[a].hist,F[b].hist)>.32&&!dawn(a,b))cand.push({i:c,from:a,to:b,exact:false,kind:"dissolve",v:m.r+m1.r+m2.r-d/60})}}
  cand.sort((a,b)=>a.v-b.v);for(const c of cand){if(out.some(o=>Math.abs(F[o.i].t-F[c.i].t)<.7))continue;
    /* the frame that is half old and half new picture */
    let bi=c.i,bk=9,f=c.from,t=c.to;for(let i=c.from+1;i<c.to;i++){const m=mix(F[c.from].tiny,F[i].tiny,F[c.to].tiny);if(Math.abs(m.k-.5)<bk){bk=Math.abs(m.k-.5);bi=i}if(m.k<.06)f=i;if(m.k>.94&&i<t)t=i}out.push({...c,i:bi,from:f,to:Math.max(t,bi)})}
  out.sort((a,b)=>a.i-b.i);
  return out.filter((b,q)=>F[b.i].t-F[q?out[q-1].i:0].t>=minGap-1e-6||(q===0&&F[b.i].t-F[0].t>=minGap-1e-6))}

/* ---- movement of the whole picture between two grey frames ---- */
function shrink(g,w,h,f){const W=w/f|0,H=h/f|0,o=new Float32Array(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++){let t=0;for(let a=0;a<f;a++)for(let b=0;b<f;b++)t+=g[(y*f+a)*w+x*f+b];o[y*W+x]=t/f/f}return[o,W,H]}
const at=(g,w,h,x,y)=>{x=x<0?0:x>w-1.001?w-1.001:x;y=y<0?0:y>h-1.001?h-1.001:y;const X=x|0,Y=y|0,a=x-X,b=y-Y,p=Y*w+X;return(g[p]*(1-a)+g[p+1]*a)*(1-b)+(g[p+w]*(1-a)+g[p+w+1]*a)*b};
export function motion(A,B,w,h){
  /* 1. a rough shift of everything, at a quarter of the size */
  const[a4,W,H]=shrink(A,w,h,4),[b4]=shrink(B,w,h,4);let best=1e9,gx=0,gy=0;const mx=Math.floor(W*.3),my=Math.floor(H*.3);
  for(let dy=-my;dy<=my;dy++)for(let dx=-mx;dx<=mx;dx++){let t=0,c=0;for(let y=Math.max(0,-dy);y<Math.min(H,H-dy);y++)for(let x=Math.max(0,-dx);x<Math.min(W,W-dx);x++){t+=Math.abs(a4[y*W+x]-b4[(y+dy)*W+x+dx]);c++}t=t/c+.02*(Math.abs(dx)+Math.abs(dy));if(t<best){best=t;gx=dx;gy=dy}}
  gx*=4;gy*=4;
  /* 2. every textured block on its own, whole pixels first and then parts of a pixel (Lucas-Kanade) */
  const R=7,P=[];
  for(let cy=R+2;cy<h-R-2;cy+=10)for(let cx=R+2;cx<w-R-2;cx+=10){
    let xx=0,yy=0,xy=0;for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++){const p=(cy+y)*w+cx+x,ix=(A[p+1]-A[p-1])/2,iy=(A[p+w]-A[p-w])/2;xx+=ix*ix;yy+=iy*iy;xy+=ix*iy}
    const tr=xx+yy,det=xx*yy-xy*xy,ev=tr/2-Math.sqrt(Math.max(0,tr*tr/4-det));if(ev<225*2.5)continue;
    let bs=1e9,bx=0,by=0;for(let dy=gy-6;dy<=gy+6;dy++)for(let dx=gx-6;dx<=gx+6;dx++){if(cx+dx-R<0||cy+dy-R<0||cx+dx+R>=w||cy+dy+R>=h)continue;let t=0;for(let y=-R;y<=R&&t<bs;y+=2)for(let x=-R;x<=R;x+=2)t+=Math.abs(A[(cy+y)*w+cx+x]-B[(cy+y+dy)*w+cx+x+dx]);if(t<bs){bs=t;bx=dx;by=dy}}
    if(bs===1e9)continue;let u=bx,v=by,ok=true;
    for(let it=0;it<6;it++){let ex=0,ey=0;for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++){const p=(cy+y)*w+cx+x,ix=(A[p+1]-A[p-1])/2,iy=(A[p+w]-A[p-w])/2,d=A[p]-at(B,w,h,cx+x+u,cy+y+v);ex+=ix*d;ey+=iy*d}
      const du=(yy*ex-xy*ey)/det,dv=(xx*ey-xy*ex)/det;u+=du;v+=dv;if(Math.abs(u-bx)>2.5||Math.abs(v-by)>2.5){ok=false;break}if(du*du+dv*dv<1e-4)break}
    if(!ok)continue;let e=0;for(let y=-R;y<=R;y+=2)for(let x=-R;x<=R;x+=2)e+=Math.abs(A[(cy+y)*w+cx+x]-at(B,w,h,cx+x+u,cy+y+v));e/=64;if(e>14)continue;
    const edge=cx<w*.2||cx>w*.8||cy<h*.2||cy>h*.8;P.push({x:cx-w/2,y:cy-h/2,u,v,wt:edge?1.6:1})}
  if(P.length<6)return{ok:false,n:P.length};
  /* 3. the movement most blocks agree on: shift, size and turn. The rest belongs to things that move by themselves. */
  const fit=Q=>{let s=0,mx=0,my=0,mu=0,mv=0;for(const p of Q){s+=p.wt;mx+=p.wt*p.x;my+=p.wt*p.y;mu+=p.wt*p.u;mv+=p.wt*p.v}mx/=s;my/=s;mu/=s;mv/=s;let d=0,a=0,b=0;for(const p of Q){const x=p.x-mx,y=p.y-my,u=p.u-mu,v=p.v-mv;d+=p.wt*(x*x+y*y);a+=p.wt*(x*u+y*v);b+=p.wt*(x*v-y*u)}a=d?a/d:0;b=d?b/d:0;return{a,b,tx:mu-a*mx+b*my,ty:mv-b*mx-a*my}};
  const err=(m,p)=>Math.hypot(m.a*p.x-m.b*p.y+m.tx-p.u,m.b*p.x+m.a*p.y+m.ty-p.v);
  let seed=7,top=null,score=-1;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647,lim=.7+.06*Math.hypot(gx,gy);
  for(let it=0;it<80;it++){const p=P[rnd()*P.length|0],q=P[rnd()*P.length|0];if(Math.hypot(p.x-q.x,p.y-q.y)<w*.2)continue;const m=fit([p,q]);if(Math.abs(m.a)>.3||Math.abs(m.b)>.3)continue;let s=0;for(const z of P)if(err(m,z)<lim)s+=z.wt;if(s>score){score=s;top=m}}
  if(!top)return{ok:false,n:P.length};
  let inl=P.filter(p=>err(top,p)<lim);for(let i=0;i<3&&inl.length>3;i++){top=fit(inl);inl=P.filter(p=>err(top,p)<lim)}
  const res=inl.length?inl.reduce((s,p)=>s+err(top,p),0)/inl.length:9,off=P.filter(p=>err(top,p)>=lim+.4);
  let ox=0,oy=0,ou=0,ov=0;for(const p of off){ox+=p.x;oy+=p.y;ou+=p.u-(top.a*p.x-top.b*p.y+top.tx);ov+=p.v-(top.b*p.x+top.a*p.y+top.ty)}const c=off.length||1;
  return{ok:inl.length/P.length>.4,n:P.length,tx:top.tx/w,ty:top.ty/h,zoom:top.a,roll:top.b,part:inl.length/P.length,res,
    own:off.length/P.length,ox:ox/c/w+.5,oy:oy/c/h+.5,ou:ou/c/w,ov:ov/c/h}}

/* ---- names for the camera movement of one shot ---- */
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const speed=(v,slow,fast)=>v<slow?"slow":v>fast?"fast":"steady";
function name(M,secs){
  /* the picture moves the other way: when it slides left, the camera goes right */
  const px=-sum(M,m=>m.tx),py=sum(M,m=>m.ty),z=sum(M,m=>Math.log(1+m.zoom)),r=sum(M,m=>m.roll)*180/Math.PI,out=[],s=Math.max(secs,.1);
  if(Math.abs(z)>.035&&Math.abs(z)/s>.012)out.push({w:Math.abs(z)*1.4,k:z>0?"push in":"pull out",v:speed(Math.abs(z)/s,.08,.35)});
  if(Math.abs(px)>.04&&Math.abs(px)/s>.018)out.push({w:Math.abs(px),k:px>0?"pan right":"pan left",v:speed(Math.abs(px)/s,.12,.6)});
  if(Math.abs(py)>.05&&Math.abs(py)/s>.022)out.push({w:Math.abs(py),k:py>0?"tilt up":"tilt down",v:speed(Math.abs(py)/s,.12,.6)});
  if(Math.abs(r)>2.5&&Math.abs(r)/s>1)out.push({w:Math.abs(r)/60,k:r>0?"roll counter-clockwise":"roll clockwise",v:speed(Math.abs(r)/s,6,30)});
  out.sort((a,b)=>b.w-a.w);return{list:out.filter((x,i)=>i<2&&x.w>out[0].w*.3),px,py,z,r}}
/* M: motion rows of one shot with their start and end time (t0,t1). */
export function camera(M,t0,t1){
  const good=M.filter(m=>m.ok),secs=t1-t0;
  if(good.length<2||good.length<M.length*.4)return{known:false,label:"camera movement not clear",phases:[],shake:0,sure:.2};
  const cuts=secs>=2.4?3:secs>=1.4?2:1,ph=[];
  for(let q=0;q<cuts;q++){const a=t0+secs*q/cuts,b=t0+secs*(q+1)/cuts,m=good.filter(x=>x.t1>a&&x.t1<=b+1e-6);if(!m.length)continue;const c=name(m,b-a),k=c.list.map(x=>x.k).join(" + ")||"still",v=c.list[0]?c.list[0].v:"";const l=ph[ph.length-1];if(l&&l.k===k){l.t1=b;if(l.v!==v)l.v="steady"}else ph.push({t0:a,t1:b,k,v})}
  const all=name(good,secs);
  /* shake: what is left when the smooth part of the path is taken away */
  let j=0,c=0;for(let i=1;i<good.length-1;i++){const f=x=>good[x].tx,g=x=>good[x].ty;j+=(f(i)-(f(i-1)+f(i+1))/2)**2+(g(i)-(g(i-1)+g(i+1))/2)**2;c++}const shake=c?Math.sqrt(j/c):0;
  const parallax=sum(good,m=>m.res)/good.length+sum(good,m=>m.own)/good.length*2;
  if(ph.length>1&&ph.every(p=>p.k==="still")&&all.list.length)ph.splice(0,9,{t0,t1,k:all.list.map(x=>x.k).join(" + "),v:all.list[0].v});
  const words=p=>p.k==="still"?"camera still":`${p.v} ${p.k}`,label=ph.map(words).join(", then ")+(shake>.0045?(all.list.length?", handheld shake":", slight handheld shake"):"");
  return{known:true,label,phases:ph.map(p=>({start:p.t0,end:p.t1,move:words(p)})),shake,parallax,px:all.px,py:all.py,zoom:Math.exp(all.z)-1,roll:all.r,still:ph.every(p=>p.k==="still"),sure:Math.min(1,good.length/M.length*(sum(good,m=>m.part)/good.length)+.15)}}

/* ---- light and colour of one shot, in words ---- */
export function light(L){
  const m=f=>L.reduce((s,x)=>s+f(x),0)/L.length,lum=m(x=>x.lum),con=m(x=>x.con),sat=m(x=>x.sat),warm=m(x=>x.warm),side=m(x=>x.side),fl=Math.sqrt(m(x=>(x.lum-lum)**2));
  const w=[lum<45?"very dark, low-key":lum<85?"dim, low-key":lum<150?"medium brightness":lum<200?"bright":"very bright, high-key",con>68?"strong contrast":con<32?"soft, flat contrast":"natural contrast"];
  if(Math.abs(side)>.12)w.push(side>0?"brighter on the left of the frame":"brighter on the right of the frame");if(fl>14)w.push("light changes during the shot");
  const c=[warm>22?"warm tones":warm<-14?"cool tones":"neutral tones",sat>125?"vivid colours":sat<45?"muted, almost grey colours":"natural colours"];
  return{light:w.join(", "),grade:c.join(", "),lum,con,sat,warm,flicker:fl}}

/* Main colours of an RGBA picture, most common first. skip(r,g,b) leaves pixels out, such as a plain background. */
export function palette(px,k=5,skip){
  const box=new Map();for(let i=0;i<px.length;i+=4){if(px[i+3]<128||skip&&skip(px[i],px[i+1],px[i+2]))continue;const q=(px[i]>>4)<<8|(px[i+1]>>4)<<4|px[i+2]>>4,b=box.get(q)||[0,0,0,0];b[0]+=px[i];b[1]+=px[i+1];b[2]+=px[i+2];b[3]++;box.set(q,b)}
  const L=[...box.values()].map(b=>({r:b[0]/b[3],g:b[1]/b[3],b:b[2]/b[3],n:b[3]})).sort((a,b)=>b.n-a.n),out=[],tot=L.reduce((s,x)=>s+x.n,0)||1;
  for(const c of L){const o=out.find(o=>Math.hypot(o.r-c.r,o.g-c.g,o.b-c.b)<48);if(o)o.n+=c.n;else if(out.length<24)out.push({...c})}
  return out.sort((a,b)=>b.n-a.n).slice(0,k).map(c=>({hex:"#"+[c.r,c.g,c.b].map(x=>Math.round(x).toString(16).padStart(2,"0")).join(""),name:colour(c.r,c.g,c.b),share:c.n/tot}))}
export function colour(r,g,b){
  const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn,s=mx?d/mx:0;
  if(mx<38)return"black";if(s<.13)return mx>225?"white":mx>160?"light grey":mx>85?"grey":"dark grey";
  let h=mx===r?(g-b)/d:mx===g?2+(b-r)/d:4+(r-g)/d;h=(h*60+360)%360;const dark=mx<120,pale=s<.35&&mx>170;
  if(h<20||h>=345)return pale?"pale pink":dark?"dark red":s<.6&&mx<200?"brown":"red";if(h<45)return pale?"cream":dark||mx<190&&s<.75?"brown":"orange";if(h<68)return pale?"cream":dark?"olive":"yellow";
  const n=h<165?"green":h<195?"teal":h<255?"blue":h<290?"purple":"pink";return(pale?"pale ":dark?"dark ":"")+n}

/* Sharpness of a grey picture inside and outside a box (0..1), to notice a blurred background. */
export function sharp(g,w,h,box){let a=0,na=0,b=0,nb=0;for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const p=y*w+x,l=Math.abs(4*g[p]-g[p-1]-g[p+1]-g[p-w]-g[p+w]);if(box&&x>box.x*w&&x<(box.x+box.w)*w&&y>box.y*h&&y<(box.y+box.h)*h){a+=l;na++}else{b+=l;nb++}}return{in:na?a/na:0,out:nb?b/nb:0,all:(a+b)/((na+nb)||1)}}
