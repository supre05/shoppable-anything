import { useState } from "react";
import { api } from "../api/client.js";

/**
 * Step 8 — Threshold Crossed -> Creator Code.
 * Standalone screen to explicitly trigger code generation for a creator_id
 * once verified_credit_count >= threshold (mirrors POST
 * /creator/{id}/generate-code — the same trigger the /admin/fast-forward
 * demo path calls automatically).
 */
export default function CreatorCode() {
  const [creatorId, setCreatorId] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const generate = async () => {
    setError(null);
    setResult(null);
    try {
      const res = await api.generateCreatorCode(Number(creatorId));
      setResult(res);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="p-4">
      <h1 className="font-semibold text-lg mb-3">Generate Creator Code</h1>
      <input
        value={creatorId}
        onChange={(e) => setCreatorId(e.target.value)}
        placeholder="Creator ID"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-3"
      />
      <button
        onClick={generate}
        className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl mb-3"
      >
        Generate
      </button>
      {error && <p className="text-sm text-red-500">{error}</p>}
      {result && (
        <div className="bg-green-50 rounded-lg p-3 text-sm">
          <p className="font-mono font-semibold">{result.code_string}</p>
          <p className="text-myntra-gray">{result.discount_pct}% off, reusable, no follower gate.</p>
        </div>
      )}
    </div>
  );
}
