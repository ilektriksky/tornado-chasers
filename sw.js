// Offline copy of the game for the Home Screen app. No version number to bump:
// - the page itself comes from the network when there is one (so updates show up at once), and from the copy when there isn't;
// - our own models, textures and icons come from the copy, and a fresh one is fetched in the background for next time;
// - the CDN scripts (pinned versions) and fonts never change, so the copy is used as is.
const CACHE = 'storm-chaser';
const HOSTS = [self.location.origin, 'https://cdnjs.cloudflare.com', 'https://cdn.jsdelivr.net', 'https://fonts.googleapis.com', 'https://fonts.gstatic.com'];
const ours = url => { try { return HOSTS.includes(new URL(url).origin); } catch (e) { return false; } };

// CDN scripts are loaded without CORS, so their responses are "opaque" (status 0) but still playable
const keep = async (req, res) => {
  if (res.status === 200 || res.type === 'opaque') {
    try { await (await caches.open(CACHE)).put(req, res.clone()); } catch (e) { /* storage full: just play online */ }
  }
  return res;
};

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || !ours(req.url)) return;
  if (req.mode === 'navigate') {
    // no-cache: ask the server every time; GitHub Pages lets browsers reuse a page for 10 minutes, which hid new versions
    e.respondWith(fetch(req, { cache: 'no-cache' }).then(res => keep(req, res)).catch(async () =>
      (await caches.match(req, { ignoreSearch: true, ignoreVary: true })) || (await caches.match(self.registration.scope)) || Response.error()));
    return;
  }
  e.respondWith(caches.match(req, { ignoreVary: true }).then(hit => {
    if (hit && new URL(req.url).origin !== self.location.origin) return hit;
    const fresh = fetch(req).then(res => keep(req, res));
    if (!hit) return fresh;
    e.waitUntil(fresh.catch(() => {}));
    return hit;
  }));
});

// the page sends the list of files it loaded before this worker took over. Fetched with CORS (every host above allows it): fonts need that
self.addEventListener('message', e => {
  if (!Array.isArray(e.data)) return;
  e.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    for (const url of new Set(e.data.filter(ours))) {
      if (await cache.match(url, { ignoreVary: true })) continue;
      try {
        const res = await keep(url, await fetch(url));
        if (url.startsWith('https://fonts.googleapis.com')) // the page can't see the font files behind this stylesheet, so read them out of it
          for (const [, f] of (await res.clone().text()).matchAll(/url\((https:[^)]+)\)/g)) await keep(f, await fetch(f));
      } catch (err) { /* try again next visit */ }
    }
  })());
});
