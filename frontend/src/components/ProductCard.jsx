import { Link } from "react-router-dom";

/**
 * Includes the similarity-score badge (Step 3 "demo visual upgrade" —
 * makes the CLIP ranking visible instead of a black box).
 *
 * Optional `reason` prop (e.g. "Because Ananya is in your style circle")
 * renders as a small attribution strip under the price — used by the
 * PageRank recommendation feed so a recommended item visibly explains
 * *why* it's there instead of looking like a generic suggestion.
 */
export default function ProductCard({ product, reason }) {
  return (
    <Link
      to={`/product/${product.id}`}
      className="block rounded-xl overflow-hidden border border-gray-100 hover:shadow-md transition-shadow"
    >
      <div className="relative aspect-square bg-gray-50">
        <img src={product.image_url} alt={product.name} className="w-full h-full object-cover" />
        {typeof product.similarity === "number" && (
          <span className="absolute top-2 right-2 bg-myntra-dark/80 text-white text-xs font-semibold px-2 py-0.5 rounded-full">
            {Math.round(product.similarity * 100)}% match
          </span>
        )}
      </div>
      <div className="p-2">
        <p className="text-sm font-medium truncate">{product.name}</p>
        <p className="text-xs text-myntra-gray uppercase tracking-wide">{product.item_type}</p>
        <p className="text-sm font-semibold mt-1">₹{product.price}</p>
        {reason && (
          <p className="text-[10px] text-myntra-pink font-medium mt-1 truncate">{reason}</p>
        )}
      </div>
    </Link>
  );
}