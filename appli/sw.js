// Garde l'application et les derniers résultats sur le téléphone, pour l'ouvrir même sans réseau.
const CACHE = "etrave-2";
const COQUILLE = ["./", "app.css", "app.js", "ouverture.js", "manifest.webmanifest", "icones/icone-192.png"];

self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(COQUILLE)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  // Le réseau d'abord, la copie gardée ensuite : les chiffres et l'application restent à jour.
  e.respondWith((async () => {
    const c = await caches.open(CACHE), cle = u.origin + u.pathname;
    try {
      const r = await fetch(e.request, { cache: "no-cache" });
      if (r.ok) await c.put(cle, r.clone());
      return r;
    } catch (erreur) {
      const garde = await c.match(cle);
      if (!garde) throw erreur;
      const h = new Headers(garde.headers); h.set("X-Hors-Ligne", "1");
      return new Response(garde.body, { status: garde.status, headers: h });
    }
  })());
});
