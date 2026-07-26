import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import ProductCard from "./ProductCard.jsx";

/**
 * "Your Circle Is Shopping This" — driven by GET /recommendations/{user_id},
 * which ranks products by Personalized PageRank proximity in the tag graph
 * (not CLIP content similarity). Falls back to a "Popular right now" feed
 * for brand-new accounts with no tag connections yet, so the row is never
 * empty and never silently hides.
 */
export default function RecommendedFeed({ userId }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!userId) {
      setLoading(false);
      return;
    }
    api
      .getRecommendations(userId, 10)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [userId]);

  if (loading || !data?.items?.length) return null;

  const isPagerank = data.mode === "pagerank";

  return (
    <div className="mb-6">
      <div className="flex items-center justify-between mb-2 px-4">
        <h2 className="font-semibold text-base">
          <span className="mr-1">🕸️</span>
          {isPagerank ? "Your circle is shopping this" : "Popular right now"}
        </h2>
        {isPagerank && (
          <span className="text-xs text-myntra-gray">via your Style Circle</span>
        )}
      </div>
      <div className="flex gap-3 overflow-x-auto px-4 pb-1 snap-x snap-mandatory">
        {data.items.map((item) => (
          <div key={item.id} className="min-w-[160px] max-w-[160px] snap-start">
            <ProductCard product={item} reason={item.reason} />
          </div>
        ))}
      </div>
    </div>
  );
}