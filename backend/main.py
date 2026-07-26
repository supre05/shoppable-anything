"""
FastAPI app init, CORS, route registration.
Run with:  uvicorn main:app --reload --port 8000
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from db import init_db
from seed_data import seed_if_empty
from routers import products, search, tags, purchase, creator, wrapped, users, otp, recommendations

app = FastAPI(title="Shoppable Anything API")

# Serve locally-ingested dataset images. Products created by ingest_dataset.py
# store an image_url of "/api/dataset/<file>"; the Vite dev proxy strips "/api"
# so the request lands here as "/dataset/<file>".
DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")
os.makedirs(DATASET_DIR, exist_ok=True)
app.mount("/dataset", StaticFiles(directory=DATASET_DIR), name="dataset")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # relaxed for hackathon demo; tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    seed_if_empty()


@app.get("/")
def health():
    return {"status": "ok", "service": "shoppable-anything-api"}


app.include_router(products.router)
app.include_router(search.router)
app.include_router(tags.router)
app.include_router(purchase.router)
app.include_router(creator.router)
app.include_router(wrapped.router)
app.include_router(users.router)
app.include_router(otp.router)
app.include_router(recommendations.router)