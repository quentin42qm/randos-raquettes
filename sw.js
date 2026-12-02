// Hors connexion : réseau d'abord, cache en secours.
// Les fonds de carte et tracés déjà consultés restent disponibles sans réseau.
const CACHE='raquettes-v5',TILES='raquettes-tuiles-v1',MAX_TILES=1500;
const FILES=['./','./index.html','./manifest.webmanifest','./icon.svg','./icon-180.png','./icon-192.png','./icon-512.png',
 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css','https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>Promise.all(FILES.map(f=>c.add(f).catch(()=>{})))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==CACHE&&x!==TILES).map(x=>caches.delete(x)))));self.clients.claim();});
async function trim(){const c=await caches.open(TILES),k=await c.keys();for(let i=0;i<k.length-MAX_TILES;i++)await c.delete(k[i]);}
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const tile=/wmts|tile\.opentopomap/.test(r.url),store=tile?TILES:CACHE;
  const own=new URL(r.url).origin===self.location.origin;
  e.respondWith((own?fetch(r.url,{cache:'no-cache'}):fetch(r)).then(res=>{if(res.ok||res.type==='opaque'){const cp=res.clone();caches.open(store).then(c=>c.put(r,cp)).then(()=>tile&&trim());}return res;})
   .catch(()=>caches.match(r).then(m=>m||(r.mode==='navigate'?caches.match('./index.html'):Response.error()))));
});
