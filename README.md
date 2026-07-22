# Shoppable Anything — MVP

Myntra WeForShe HackerRamp 2026 · Theme 3: Fashion is Identity

This is a runnable implementation of the technical MVP workflow: screenshot →
CLIP visual search → faceted results → Give Credit tagging → mock checkout
with anti-gaming checks → Creator Codes → Myntra Wrapped with a Style Circle
graph.

**BART review-summarization is intentionally NOT implemented** (per request)
— the ProductDetail page only ships the Give Credit tag prompt + Buy button,
no AI summary line. `backend/routers/reviews.py` from the original directory
plan is omitted entirely.

## Prerequisites
- Python 3.10+
- Node.js 18+
- Internet access (CLIP model download on first run, ~600MB; seed images
  fetched from picsum.photos)

## 1. Backend setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

First startup will download the CLIP model (`clip-ViT-B-32`) and compute
embeddings for the 17 seeded products — this takes a minute or two the very
first time only. Visit http://localhost:8000/docs for interactive API docs.

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:5173. The Vite dev server proxies `/api/*` to the
FastAPI backend on port 8000 (see `vite.config.js`).

## 3. Demo walkthrough (matches the spec's Step 0–9 order)

1. **Home** — browse the seeded catalog, or tap "Upload Screenshot" to
   simulate the share-target flow (iOS fallback path; on an installed
   Android PWA, sharing an image into the app via the OS share sheet hits
   the same flow through `ShareReceive.jsx`).
2. **Results** — CLIP similarity scores + zero-shot "detected: top, bag"
   chips, with tappable item-type facet filters.
3. **Product Detail** — tap "Tag" to credit a creator handle (try one of
   the seeded demo handles: `ravi_streetstyle`, `dana_kicks`,
   `minimalfitscasey`), then "Buy Now".
4. **Checkout** — place the mock order. If a matching pending tag exists
   for that user/product, it converts to `verified_pending_return`.
5. **Fast-forward the return window** — call
   `POST /admin/fast-forward` (via `/docs` or curl) to promote held
   credits to `verified` and auto-generate a Creator Code once a creator
   crosses the threshold (default: 3 verified credits). This stands in for
   waiting out `HOLD_WINDOW_SECONDS` in real time.
6. **Creator Dashboard** — register a creator (or reuse a seeded handle's
   phone number), verify via bio-code, view pending/held/verified counts
   and any active code.
7. **Wrapped** — once the OR-gate unlock condition is met (2+ purchases OR
   2+ tags given OR 1+ verification received), view the recap + the D3
   Style Circle force graph.

## Notable simplifications vs. the full spec
- **Zero-shot item detection** returns whole-image labels (CLIP text-image
  similarity), not true per-region bounding boxes — a real object detector
  is out of scope for hackathon timeline.
- **Return-window hold** uses `/admin/fast-forward` as a manual demo
  trigger rather than a background job waiting on real elapsed time.
- **Auth** is mock-only: `POST /users` creates a throwaway user keyed by
  phone number; there's no password/session layer.
- **Seed images** are `picsum.photos` placeholders, not real fashion
  photos — swap `PRODUCTS` in `backend/seed_data.py` for real image URLs to
  get meaningful CLIP similarity results.
- **BART review summarization** — omitted per request. If you want it
  back, it plugs into `ProductDetail.jsx` (a summary line above the Buy
  button) and a new `backend/routers/reviews.py` that pulls
  `creator_handle` values from the `tags` table for a given `product_id`
  and feeds them to a `facebook/bart-large-cnn` summarization pipeline.
