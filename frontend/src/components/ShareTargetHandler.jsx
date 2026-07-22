/**
 * Reads the image the service worker stashed in the Cache API (see
 * public/service-worker.js) after intercepting the OS share_target POST,
 * and hands it back as a File so ShareReceive.jsx can forward it to
 * POST /search exactly like a manually-uploaded screenshot.
 */
export async function readSharedImage() {
  if (!("caches" in window)) return null;
  const cache = await caches.open("share-target-cache-v1");
  const response = await cache.match("/shared-image");
  if (!response) return null;
  const blob = await response.blob();
  await cache.delete("/shared-image");
  return new File([blob], "shared-image.png", { type: blob.type || "image/png" });
}
