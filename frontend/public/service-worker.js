/**
 * PWA installability + Web Share Target interception.
 *
 * The manifest's share_target block registers this app in the native OS
 * share sheet. When the OS POSTs a shared image to /share-target,
 * this service worker intercepts that POST (per the Web Share Target spec —
 * the browser cannot hand a raw multipart POST directly to a React route),
 * stashes the file in a temporary Cache, then redirects the browser to the
 * ShareReceive.jsx page, which reads the file back out and forwards it to
 * POST /search.
 *
 * The fetch handler also passes through all other requests normally —
 * Chrome's installability check requires a real controlling fetch handler,
 * not one that only reacts to a single path.
 */
const SHARE_CACHE = "share-target-cache-v1";
const APP_CACHE = "shoppable-anything-shell-v1";

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  if (url.pathname === "/share-target" && event.request.method === "POST") {
    event.respondWith(
      (async () => {
        const formData = await event.request.formData();
        const file = formData.get("image");

        if (file) {
          const cache = await caches.open(SHARE_CACHE);
          await cache.put("/shared-image", new Response(file));
        }

        return Response.redirect("/share-receive", 303);
      })()
    );
    return;
  }

  // Let every other request pass through normally, but respond via the SW
  // so Chrome recognizes this as a real controlling service worker.
  event.respondWith(fetch(event.request));
});