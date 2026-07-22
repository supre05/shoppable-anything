import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";
import TagPrompt from "../components/TagPrompt.jsx";

/**
 * Step 5 — Product Detail + Give Credit.
 * NOTE: the BART review-summary add-on described in the spec is
 * intentionally omitted here per request — this PDP only implements the
 * Give Credit tag prompt + purchase entry point.
 */
export default function ProductDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, ensureUser, incrementTagsGiven, inspirationHandle } = useUserStore();
  const [product, setProduct] = useState(null);
  const [tagged, setTagged] = useState(false);
  const [taggedHandle, setTaggedHandle] = useState(null);

  useEffect(() => {
    api.getProduct(id).then(setProduct);
    ensureUser();
  }, [id]);

  const handleTag = async (handle) => {
    const current = await ensureUser();
    await api.createTag(current.id, Number(id), handle);
    setTagged(true);
    setTaggedHandle(handle);
    incrementTagsGiven();
  };

  if (!product) return <p className="p-4 text-sm text-myntra-gray">Loading…</p>;

  return (
    <div className="p-4">
      <img src={product.image_url} alt={product.name} className="w-full aspect-square object-cover rounded-xl mb-3" />
      <h1 className="text-lg font-semibold">{product.name}</h1>
      <p className="text-xs text-myntra-gray uppercase tracking-wide mb-1">{product.item_type}</p>
      <p className="text-xl font-bold mb-4">₹{product.price}</p>

      <div className="mb-4">
        <p className="text-sm font-medium mb-2">Give Credit</p>
        <TagPrompt onSubmit={handleTag} submitted={tagged} initialValue={inspirationHandle || ""} />
        {tagged && (
          <p className="text-xs text-myntra-gray mt-1">
            Credited to @{taggedHandle} — this converts to real credit only if you purchase.
          </p>
        )}
      </div>

      <button
        onClick={() => navigate(`/checkout/${id}`)}
        className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl"
      >
        Buy Now — ₹{product.price}
      </button>
    </div>
  );
}
