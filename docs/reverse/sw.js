/* Lets this one folder use several processor cores for the free models (cross-origin isolation). It keeps no copies. */
self.addEventListener("install",()=>self.skipWaiting());self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>{const r=e.request;if(r.method!=="GET"||new URL(r.url).origin!==location.origin||(r.cache==="only-if-cached"&&r.mode!=="same-origin")||r.headers.has("range"))return;
  if(/\/out\.html$/.test(new URL(r.url).pathname))return;
  if(r.mode!=="navigate"&&r.destination!=="worker"&&r.destination!=="sharedworker"&&r.destination!=="script")return;
  e.respondWith(fetch(r).then(a=>{if(!a.ok||a.type==="opaqueredirect"||a.redirected)return a;const h=new Headers(a.headers);h.set("Cross-Origin-Opener-Policy","same-origin");h.set("Cross-Origin-Embedder-Policy","credentialless");h.set("Cross-Origin-Resource-Policy","same-origin");return new Response(a.body,{status:a.status,statusText:a.statusText,headers:h})}))});
