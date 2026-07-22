import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";

/**
 * Step 6 — Purchase (Mock Checkout).
 * Mock payment step with an optional Creator Code field. On submit,
 * POST /purchase runs the self-tag check + return-window hold logic and
 * applies the code discount if valid.
 */
export default function Checkout() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, ensureUser } = useUserStore();
  const [product, setProduct] = useState(null);
  const [creatorCode, setCreatorCode] = useState("");
  const [placing, setPlacing] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    api.getProduct(id).then(setProduct);
  }, [id]);

  const placeOrder = async () => {
    setPlacing(true);
    try {
      const current = await ensureUser();
      const res = await api.makePurchase(current.id, Number(id), creatorCode.trim() || null);
      setResult(res);
    } catch (err) {
      alert(`Purchase failed: ${err.message}`);
    } finally {
      setPlacing(false);
    }
  };

  if (!product) return <p className="p-4 text-sm text-myntra-gray">Loading…</p>;

  if (result) {
    const finalPrice =
      result.discount_applied_pct > 0
        ? Math.round(product.price * (1 - result.discount_applied_pct / 100))
        : product.price;

    return (
      <div className="p-4 text-center">
        <div className="text-4xl mb-2">✅</div>
        <h2 className="font-semibold text-lg mb-1">Order placed</h2>
        <p className="text-sm text-myntra-gray mb-3">{result.message}</p>
        {result.discount_applied_pct > 0 && (
          <p className="text-sm mb-1">
            Code <span className="font-mono font-semibold">{result.creator_code_used}</span> applied —
            {" "}{result.discount_applied_pct}% off
          </p>
        )}
        <p className="font-bold text-xl mb-4">₹{finalPrice}</p>
        <button
          onClick={() => navigate("/wrapped")}
          className="w-full bg-myntra-dark text-white font-semibold py-3 rounded-xl"
        >
          See your Wrapped progress
        </button>
      </div>
    );
  }

  return (
    <div className="p-4">
      <h1 className="font-semibold text-lg mb-3">Checkout</h1>
      <div className="flex items-center gap-3 mb-4">
        <img src={product.image_url} alt={product.name} className="w-16 h-16 object-cover rounded-lg" />
        <div>
          <p className="text-sm font-medium">{product.name}</p>
          <p className="text-sm text-myntra-gray">₹{product.price}</p>
        </div>
      </div>

      <label className="text-sm font-medium block mb-1">Creator Code (optional)</label>
      <input
        value={creatorCode}
        onChange={(e) => setCreatorCode(e.target.value)}
        placeholder="e.g. RAVI_STREETSTYLE3"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-4 outline-none focus:border-myntra-pink"
      />

      <button
        onClick={placeOrder}
        disabled={placing}
        className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
      >
        {placing ? "Placing order…" : `Pay ₹${product.price} (mock)`}
      </button>
    </div>
  );
}
