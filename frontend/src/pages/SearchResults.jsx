import { useState, useMemo } from "react";
import { useLocation } from "react-router-dom";
import { useUserStore } from "../state/userStore.jsx";
import { api } from "../api/client.js";
import ProductCard from "../components/ProductCard.jsx";
import FilterChips from "../components/FilterChips.jsx";
import DetectionOverlay from "../components/DetectionOverlay.jsx";

/**
 * Step 3 output + Step 4 — Faceted Results.
 * Grouping by item_type happens client-side on the already-returned result
 * set. Also hosts the optional "who inspired this look?" box: the handle is
 * remembered (and a pending credit is placed on the top match) so the shopper
 * can attribute the whole look up front, before drilling into a product.
 */
export default function SearchResults() {
  const { searchResults, detections, user, inspirationHandle, setInspirationHandle } =
    useUserStore();
  const location = useLocation();
  const uploadedImageUrl = location.state?.uploadedImageUrl;
  const [activeType, setActiveType] = useState("all");

  const [inspHandle, setInspHandle] = useState("");
  const [inspSaved, setInspSaved] = useState(false);
  const [inspError, setInspError] = useState(null);

  const availableTypes = useMemo(
    () => [...new Set(searchResults.map((r) => r.item_type))],
    [searchResults]
  );

  const filtered =
    activeType === "all" ? searchResults : searchResults.filter((r) => r.item_type === activeType);

  const saveInspiration = async () => {
    const handle = inspHandle.trim().replace(/^@/, "");
    if (!handle) return;
    setInspError(null);
    try {
      setInspirationHandle(handle);
      // Place a pending credit on the top match so the attribution counts
      // toward that creator once a purchase happens.
      if (user && searchResults[0]) {
        await api.createTag(user.id, searchResults[0].id, handle);
      }
      setInspSaved(true);
    } catch (err) {
      setInspError(err.message);
    }
  };

  return (
    <div className="p-4">
      {uploadedImageUrl && (
        <div className="mb-3">
          <DetectionOverlay imageSrc={uploadedImageUrl} detections={detections} />
        </div>
      )}

      <h2 className="font-semibold mb-1">Matches for your look</h2>
      {detections.length > 0 && (
        <p className="text-xs text-myntra-gray mb-2">
          Detected in this look:{" "}
          {detections.map((d) => d.label).join(", ")}
        </p>
      )}

      {/* Optional "who inspired this look" attribution */}
      <div className="bg-pink-50 border border-pink-100 rounded-xl p-3 mb-4">
        {inspSaved || inspirationHandle ? (
          <p className="text-sm text-myntra-dark">
            ✨ Inspired by{" "}
            <span className="font-semibold text-myntra-pink">
              @{inspirationHandle || inspHandle.replace(/^@/, "")}
            </span>{" "}
            — we'll credit them if you buy.
          </p>
        ) : (
          <>
            <label className="text-sm font-medium block mb-1">
              Who inspired this look? <span className="text-myntra-gray font-normal">(optional)</span>
            </label>
            <div className="flex gap-2">
              <input
                value={inspHandle}
                onChange={(e) => setInspHandle(e.target.value)}
                placeholder="@someone"
                className="flex-1 border border-gray-200 rounded-lg px-3 py-2 text-sm outline-none focus:border-myntra-pink"
                onKeyDown={(e) => e.key === "Enter" && saveInspiration()}
              />
              <button
                onClick={saveInspiration}
                disabled={!inspHandle.trim()}
                className="bg-myntra-pink text-white text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-40"
              >
                Tag
              </button>
            </div>
            {inspError && <p className="text-xs text-red-500 mt-1">{inspError}</p>}
          </>
        )}
      </div>

      <FilterChips activeType={activeType} onChange={setActiveType} availableTypes={availableTypes} />

      {filtered.length === 0 ? (
        <p className="text-sm text-myntra-gray py-8 text-center">
          No matches yet — try Shop Anything or upload a screenshot from Home.
        </p>
      ) : (
        <div className="grid grid-cols-2 gap-3 mt-2">
          {filtered.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  );
}
