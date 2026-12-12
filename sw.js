const CACHE = 'hsk-v1';
const PRECACHE = [
  './',
  './index.html',
  './manifest.json',
  './icon.svg',
  './icon-maskable.svg',
  './data/hsk1.json',
  './data/hsk2.json',
  './data/hsk3.json',
  './data/hsk4.json',
  './data/hsk5.json',
  './data/hsk6.json'
];

self.addEventListener('install', e=>{
  e.waitUntil(
    caches.open(CACHE).then(c=>c.addAll(PRECACHE).catch(err=>console.warn('Precache partial',err)))
      .then(()=>self.skipWaiting())
  );
});

self.addEventListener('activate', e=>{
  e.waitUntil(
    caches.keys().then(keys=>Promise.all(
      keys.filter(k=>k!==CACHE).map(k=>caches.delete(k))
    )).then(()=>self.clients.claim())
  );
});

self.addEventListener('fetch', e=>{
  const req = e.request;
  if(req.method !== 'GET') return;
  const url = new URL(req.url);
  if(url.origin !== location.origin) return;

  if(url.pathname.endsWith('.json')){
    // stale-while-revalidate
    e.respondWith((async ()=>{
      const cache = await caches.open(CACHE);
      const cached = await cache.match(req);
      const fetchPromise = fetch(req).then(res=>{
        if(res.ok) cache.put(req,res.clone());
        return res;
      }).catch(()=>cached);
      return cached || fetchPromise;
    })());
    return;
  }

  // cache-first with network fallback
  e.respondWith((async ()=>{
    const cached = await caches.match(req);
    if(cached) return cached;
    try{
      const res = await fetch(req);
      if(res.ok){
        const cache = await caches.open(CACHE);
        cache.put(req,res.clone());
      }
      return res;
    }catch(err){
      return new Response('Offline', {status:503, statusText:'Offline'});
    }
  })());
});