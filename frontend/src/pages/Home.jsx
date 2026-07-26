import { useEffect, useState, useRef, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";
import ProductCard from "../components/ProductCard.jsx";
import RecommendedFeed from "../components/RecommendedFeed.jsx";

/**
 * Step 0 — App Open / Home.
 *
 * Redesigned as a generic-shopping-app landing page: hero CTA up top, then
 * the catalog broken into horizontally-scrolling "collections" by
 * item_type instead of one flat grid. The top nav (Shop Anything / Creators
 * / Wrapped) already lives in App.jsx's global header, so this page stays
 * focused on the collections themselves.
 *
 * Also doubles as the iOS fallback entry point: "Upload Screenshot" opens
 * the native gallery picker directly, since iOS Safari doesn't support the
 * Web Share Target API (Android gets there via the native share sheet ->
 * ShareReceive.jsx instead).
 */

const COLLECTION_META = {
  top: { label: "Tops", emoji: "👕" },
  bottom: { label: "Bottoms", emoji: "👖" },
  dress: { label: "Dresses", emoji: "👗" },
  shoes: { label: "Shoes", emoji: "👟" },
  bag: { label: "Bags", emoji: "👜" },
};
const COLLECTION_ORDER = ["top", "bottom", "dress", "shoes", "bag"];

function CollectionRow({ title, emoji, products }) {
  if (!products.length) return null;
  return (
    <div className="mb-6">
      <div className="flex items-center justify-between mb-2 px-4">
        <h2 className="font-semibold text-base">
          <span className="mr-1">{emoji}</span>
          {title}
        </h2>
        <span className="text-xs text-myntra-gray">{products.length} items</span>
      </div>
      <div className="flex gap-3 overflow-x-auto px-4 pb-1 snap-x snap-mandatory">
        {products.map((p) => (
          <div key={p.id} className="min-w-[160px] max-w-[160px] snap-start">
            <ProductCard product={p} />
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Home() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [currentUserId, setCurrentUserId] = useState(null);
  const fileInputRef = useRef(null);
  const navigate = useNavigate();
  const { setSearchResults, setDetections, ensureUser } = useUserStore();

  useEffect(() => {
    api.getProducts().then(setProducts).finally(() => setLoading(false));
    ensureUser().then((current) => {
      if (current) setCurrentUserId(current.id);
    });
  }, []);

  const collections = useMemo(() => {
    const grouped = {};
    for (const p of products) {
      const key = p.item_type;
      if (!grouped[key]) grouped[key] = [];
      grouped[key].push(p);
    }
    return grouped;
  }, [products]);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const { results, detections } = await api.searchByImage(file);
      setSearchResults(results);
      setDetections(detections);
      navigate("/results", { state: { uploadedImageUrl: URL.createObjectURL(file) } });
    } catch (err) {
      alert(`Search failed: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const knownKeys = COLLECTION_ORDER.filter((k) => (collections[k] || []).length > 0);
  const extraKeys = Object.keys(collections).filter((k) => !COLLECTION_ORDER.includes(k));

  return (
    <div className="p-4 pb-8">
      {/* Hero */}
      <div className="bg-gradient-to-r from-myntra-pink to-pink-400 text-white rounded-2xl p-4 mb-5">
        <p className="font-semibold mb-1">Screenshot any outfit. Shop it instantly.</p>
        <p className="text-sm text-white/90 mb-3">
          Android: share a screenshot straight into this app. iOS: upload it below, or tap
          "Shop Anything" above for camera + gallery.
        </p>
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          className="bg-white text-myntra-pink text-sm font-semibold px-4 py-2 rounded-lg"
        >
          {uploading ? "Matching…" : "Upload Screenshot"}
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={handleFileUpload}
        />
      </div>

      {/* PageRank recommendation feed — driven by the tag graph, not CLIP similarity */}
      <RecommendedFeed userId={currentUserId} />

      {/* Collections */}
      {loading ? (
        <p className="text-sm text-myntra-gray px-0">Loading collections…</p>
      ) : products.length === 0 ? (
        <p className="text-sm text-myntra-gray">
          No products in the catalog yet — run <code>python ingest_dataset.py</code> in
          backend/ (or restart the backend to auto-seed demo products).
        </p>
      ) : (
        <>
          <h2 className="font-bold text-lg mb-1">Browse collections</h2>
          <div className="-mx-4">
            {knownKeys.map((key) => (
              <CollectionRow
                key={key}
                title={COLLECTION_META[key].label}
                emoji={COLLECTION_META[key].emoji}
                products={collections[key]}
              />
            ))}
            {/* Any item_type outside the known four (e.g. from a custom
                ingested dataset) still renders instead of silently vanishing. */}
            {extraKeys.map((key) => (
              <CollectionRow
                key={key}
                title={key.charAt(0).toUpperCase() + key.slice(1)}
                emoji="🛍️"
                products={collections[key]}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}