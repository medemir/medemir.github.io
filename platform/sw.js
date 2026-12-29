// Offline use: newest page when online, saved copy when not. Recordings are kept once heard or saved.
const SHELL = 'platform-shell', AUDIO = 'platform-audio', FILES = ['./', 'gate.js', 'platform.bin', 'manifest.webmanifest', 'icon-180.png', 'three.min.js'];
self.addEventListener('install', e => e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
const keep = async (name, req, res) => { if (res.ok) await (await caches.open(name)).put(req, res.clone()); return res };
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url); if (r.method !== 'GET') return;
  if (u.pathname.includes('/platform/audio/')) e.respondWith(caches.match(r.url).then(m => m || fetch(r.url).then(x => keep(AUDIO, r.url, x))));
  else if (u.hostname.startsWith('fonts.')) e.respondWith(caches.match(r).then(m => m || fetch(r).then(x => keep(SHELL, r, x))));
  else if (u.origin === location.origin) e.respondWith((async () => { const old = await caches.match(r, { ignoreSearch: true }), net = fetch(r, { cache: 'no-cache' }).then(x => keep(SHELL, r, x)); if (!old) return net; net.catch(() => { }); return Promise.race([net, new Promise((_, j) => setTimeout(j, 5000))]).catch(() => old) })());
});
