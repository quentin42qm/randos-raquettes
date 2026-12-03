// Hors connexion.
// - Appli (page, icônes, Leaflet) : réseau d'abord, mais si le réseau traîne plus de 4 s
//   (montagne, une barre), on ouvre la version enregistrée et on met à jour en arrière-plan.
// - Fonds de carte : version enregistrée d'abord (plus rapide, économise les données), réseau sinon.
// - randos.json (liste des sorties et tracés) : comme l'appli.
// - Météo (Open-Meteo) : réseau d'abord ; chaque prévision reçue est gardée avec son heure (en-tête x-fetched)
//   pour que l'appli affiche son âge réel hors réseau. Rafraîchie en arrière-plan (periodicsync) quand Chrome le permet.
// - Le reste : réseau d'abord, cache en secours.
const CACHE='raquettes-v11',TILES='raquettes-tuiles-v2',METEO='raquettes-meteo',MAX_TILES=4000,SLOW=4000;
const FILES=['./','./index.html','./randos.json','./manifest.webmanifest','./icon.svg','./icon-180.png','./icon-192.png','./icon-512.png',
 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css','https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js',
 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/layers.png','https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/layers-2x.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>Promise.all(FILES.map(f=>c.add(f).catch(()=>{})))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==CACHE&&x!==TILES&&x!==METEO).map(x=>caches.delete(x)))));self.clients.claim();});
let trimming=false;
async function trim(){if(trimming)return;trimming=true;try{const c=await caches.open(TILES),k=await c.keys();for(let i=0;i<k.length-MAX_TILES;i++)await c.delete(k[i]);}finally{trimming=false;}}
function save(store,r,res){if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();return caches.open(store).then(c=>c.put(r,cp));}return Promise.resolve();}
function fromCache(r){return caches.match(r).then(m=>m||(r.mode==='navigate'?caches.match('./index.html'):undefined));}
// météo : copie horodatée ; on ne garde que les 12 dernières requêtes
async function saveWx(url,res){const b=await res.blob(),c=await caches.open(METEO);
  await c.put(url,new Response(b,{headers:{'content-type':'application/json','x-fetched':String(Date.now())}}));
  const k=await c.keys();for(let i=0;i<k.length-12;i++)await c.delete(k[i]);}
function meteo(e,r){
  const old=()=>caches.open(METEO).then(c=>c.match(r.url));
  e.respondWith(fetch(r).then(res=>{if(res.ok){e.waitUntil(saveWx(r.url,res.clone()).catch(()=>{}));return res;}
    return old().then(m=>m||res);}).catch(()=>old().then(m=>m||Response.error())));}
self.addEventListener('periodicsync',e=>{if(e.tag!=='meteo')return;
  e.waitUntil(caches.open(METEO).then(c=>c.keys()).then(k=>Promise.all(k.map(q=>fetch(q.url).then(res=>res.ok?saveWx(q.url,res):null).catch(()=>{})))));});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET'||!r.url.startsWith('http'))return;
  if(r.url.includes('api.open-meteo.com')){meteo(e,r);return;}
  const tile=/wmts|tile\.opentopomap/.test(r.url),own=new URL(r.url).origin===self.location.origin;
  if(tile){
    e.respondWith(caches.match(r).then(m=>{if(m)return m;const f=fetch(r);e.waitUntil(f.then(res=>save(TILES,r,res)).then(trim).catch(()=>{}));return f;}));
    return;
  }
  const net=own?fetch(r.url,{cache:'no-cache'}):fetch(r);
  e.waitUntil(net.then(res=>save(CACHE,r,res)).catch(()=>{})); // enregistré même si la réponse arrive après les 4 s
  if(!own){e.respondWith(net.catch(()=>fromCache(r).then(m=>m||Response.error())));return;}
  // appli : on attend le réseau au plus 4 s si une version enregistrée existe
  e.respondWith(new Promise(resolve=>{
    let done=false;const finish=v=>{if(!done&&v){done=true;resolve(v);}};
    const t=setTimeout(()=>fromCache(r).then(finish),SLOW);
    net.then(res=>{clearTimeout(t);finish(res);})
       .catch(()=>{clearTimeout(t);fromCache(r).then(m=>{finish(m);finish(Response.error());});});
  }));
});
