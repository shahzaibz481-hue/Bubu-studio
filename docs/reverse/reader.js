/* Runs beside the page: names the kind of place, light and style of a picture (small model, stored here) and, when
   asked, describes a picture in a sentence (Florence-2, about 235 MB, fetched once from Hugging Face and kept). */
import{env,CLIPVisionModelWithProjection,AutoProcessor,Florence2ForConditionalGeneration,RawImage}from"./vendor/tf/transformers.min.js";
const here=new URL("./vendor/",import.meta.url).href;
env.localModelPath=here+"models/";env.allowLocalModels=true;env.backends.onnx.wasm.wasmPaths={mjs:here+"tf/ort-wasm-simd-threaded.asyncify.mjs",wasm:here+"tf/ort-wasm-simd-threaded.asyncify.wasm"};env.backends.onnx.wasm.numThreads=self.crossOriginIsolated?Math.min(4,navigator.hardwareConcurrency||1):1;
const BIG="onnx-community/Florence-2-base-ft",REV="e88a44eaf3791a35eae0c5a47b3dbcd36e67eb6f";
let clip,labels,big;
async function small(){if(!clip){const[m,p,l]=await Promise.all([CLIPVisionModelWithProjection.from_pretrained("tinyclip",{dtype:"q8",device:"wasm",local_files_only:true}),AutoProcessor.from_pretrained("tinyclip",{local_files_only:true}),fetch(here+"models/tinyclip/labels.json").then(r=>r.json())]);
    for(const g in l.groups)l.groups[g]=l.groups[g].map(([n,k,b])=>{const s=atob(b),v=new Float32Array(l.dim);for(let i=0;i<l.dim;i++)v[i]=((s.charCodeAt(i)<<24)>>24)*k;return[n,v]});clip={m,p};labels=l}}
async function name(img){
  await small();const{image_embeds:e}=await clip.m(await clip.p(img)),v=e.data;let n=0;for(const x of v)n+=x*x;n=Math.sqrt(n);const out={};
  for(const g in labels.groups){const s=labels.groups[g].map(([k,t])=>{let d=0;for(let i=0;i<t.length;i++)d+=t[i]*v[i];return[k,d/n*labels.scale]}),m=Math.max(...s.map(x=>x[1])),z=s.reduce((a,x)=>a+Math.exp(x[1]-m),0);out[g]=s.map(([k,x])=>[k,Math.exp(x-m)/z]).sort((a,b)=>b[1]-a[1]).slice(0,3)}
  return out}
async function describe(img,task="<MORE_DETAILED_CAPTION>"){
  if(!big){const files={},opt={revision:REV,progress_callback:p=>{if(p.status==="progress"&&p.total){files[p.file]=[p.loaded,p.total];const f=Object.values(files);postMessage({load:f.reduce((a,x)=>a+x[0],0),of:Math.max(233e6,f.reduce((a,x)=>a+x[1],0))})}}};
    const[m,p]=[await Florence2ForConditionalGeneration.from_pretrained(BIG,{...opt,device:"wasm",dtype:{embed_tokens:"int8",vision_encoder:"int8",encoder_model:"int8",decoder_model_merged:"q4"}}),await AutoProcessor.from_pretrained(BIG,opt)];big={m,p}}
  const i=await big.p(img,big.p.construct_prompts(task)),o=await big.m.generate({...i,max_new_tokens:110}),r=big.p.post_process_generation(big.p.batch_decode(o,{skip_special_tokens:false})[0],task,img.size);return String(r[task]||"").trim()}
self.onmessage=async e=>{const{id,do:what,blob}=e.data;try{const img=await RawImage.fromBlob(blob);postMessage({id,ok:what==="name"?await name(img):await describe(img)})}catch(x){postMessage({id,error:String(x&&x.message||x)})}};
