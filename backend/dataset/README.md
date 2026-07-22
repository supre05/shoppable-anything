# CLIP search dataset

Put your own product photos here so visual search matches against real
inventory instead of placeholder images.

## Steps

1. **Add images** to this folder — `.jpg`, `.jpeg`, `.png`, or `.webp`.
   Use one clear photo per product (plain background works best for CLIP).

2. **Describe them** in a `catalog.json` file in this folder. Copy
   `catalog.example.json` to `catalog.json` and edit it:

   ```json
   [
     { "file": "red_slip_dress.jpg", "name": "Scarlet Slip Dress", "item_type": "top", "price": 2499 }
   ]
   ```

   - `file` — must match the image filename in this folder exactly.
   - `item_type` — one of `top`, `bottom`, `bag`, `shoes`.
   - `name`, `price` — shown in the UI.

   (You can skip `catalog.json` entirely — the ingest script will then
   auto-discover every image and guess the type from the filename.)

3. **Ingest** from the `backend/` folder:

   ```bash
   python ingest_dataset.py           # add these to the catalog
   python ingest_dataset.py --reset   # replace the whole catalog first
   ```

   This computes a CLIP embedding per image and stores it in the database.

4. **Run the app** — uploads/photos are now compared against these products.

Images are served by the API at `/api/dataset/<file>`.
