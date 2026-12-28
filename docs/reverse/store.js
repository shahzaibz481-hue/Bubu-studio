/* Projects and characters are kept in this browser only (IndexedDB). Nothing here talks to a server. */
let db;const open=()=>db||(db=new Promise((ok,no)=>{const r=indexedDB.open("bubu-reverse",1);r.onupgradeneeded=()=>{for(const s of["projects","characters"])r.result.createObjectStore(s,{keyPath:"id"})};r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)}));
const run=async(s,mode,f)=>{const d=await open();return new Promise((ok,no)=>{const t=d.transaction(s,mode),r=f(t.objectStore(s));t.oncomplete=()=>ok(r&&r.result);t.onerror=t.onabort=()=>no(t.error)})};
export const all=s=>run(s,"readonly",o=>o.getAll()).then(a=>a.sort((x,y)=>(y.updated||0)-(x.updated||0)));
export const get=(s,id)=>run(s,"readonly",o=>o.get(id));
export const put=(s,v)=>{v.updated=Date.now();return run(s,"readwrite",o=>o.put(v))};
export const del=(s,id)=>run(s,"readwrite",o=>o.delete(id));
export const newId=()=>crypto.randomUUID?crypto.randomUUID():Date.now().toString(36)+Math.random().toString(36).slice(2);
const KEY="re-settings",BASE={model:"omni",aspect:"auto",sensitivity:"1",style:"",avoid:""};
export const settings={get(){try{return{...BASE,...JSON.parse(localStorage.getItem(KEY)||"{}")}}catch(e){return{...BASE}}},set(v){try{localStorage.setItem(KEY,JSON.stringify({...settings.get(),...v}))}catch(e){}}};
