/**
 * Fetch wrappers for backend endpoints.
 * All calls go through /api/* which vite.config.js proxies to
 * http://localhost:8000 in dev. In production, point BASE_URL at the
 * deployed FastAPI host instead.
 */
const BASE_URL = "/api";

async function handle(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  // --- products ---
  getProducts: () => fetch(`${BASE_URL}/products`).then(handle),
  getProduct: (id) => fetch(`${BASE_URL}/products/${id}`).then(handle),

  // --- search (CLIP) ---
  searchByImage: (file) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${BASE_URL}/search`, { method: "POST", body: form }).then(handle);
  },

  // --- otp (phone verification, shared by login + creator register) ---
  requestOtp: (phone) =>
    fetch(`${BASE_URL}/otp/request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone }),
    }).then(handle),

  // --- users (login) ---
  createUser: (name, phone, otp) =>
    fetch(`${BASE_URL}/users`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, phone, otp }),
    }).then(handle),

  // --- tags (Give Credit) ---
  createTag: (user_id, product_id, creator_handle) =>
    fetch(`${BASE_URL}/tags`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id, product_id, creator_handle }),
    }).then(handle),

  getTagsForProduct: (productId) => fetch(`${BASE_URL}/tags/product/${productId}`).then(handle),

  // --- purchase ---
  makePurchase: (user_id, product_id, creator_code) =>
    fetch(`${BASE_URL}/purchase`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id, product_id, creator_code: creator_code || null }),
    }).then(handle),

  fastForwardReturnWindow: () => fetch(`${BASE_URL}/admin/fast-forward`, { method: "POST" }).then(handle),

  // --- creators ---
  registerCreator: (handleName, phone, otp) =>
    fetch(`${BASE_URL}/creator/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ handle: handleName, phone, otp }),
    }).then(handle),

  verifyCreator: (creator_id, bio_contains_code) =>
    fetch(`${BASE_URL}/creator/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ creator_id, bio_contains_code }),
    }).then(handle),

  getCreatorDashboard: (creatorId) => fetch(`${BASE_URL}/creator/${creatorId}/dashboard`).then(handle),

  generateCreatorCode: (creatorId) =>
    fetch(`${BASE_URL}/creator/${creatorId}/generate-code`, { method: "POST" }).then(handle),

  // --- wrapped ---
  getWrapped: (userId) => fetch(`${BASE_URL}/wrapped/${userId}`).then(handle),

  // --- recommendations (PageRank over the tag graph) ---
  getRecommendations: (userId, limit = 10) =>
    fetch(`${BASE_URL}/recommendations/${userId}?limit=${limit}`).then(handle),
};