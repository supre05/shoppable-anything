import { useState } from "react";

/**
 * "Tag who inspired this look" — one-tap free-text field.
 * No scraping, no API dependency: creator_handle is user-typed text only,
 * POSTed as a pending row via onSubmit.
 */
export default function TagPrompt({ onSubmit, submitted, initialValue = "" }) {
  const [handle, setHandle] = useState(initialValue);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    if (!handle.trim()) return;
    setLoading(true);
    try {
      await onSubmit(handle.trim());
      setHandle("");
    } finally {
      setLoading(false);
    }
  };

  if (submitted) {
    return (
      <div className="rounded-lg bg-green-50 text-green-700 text-sm px-3 py-2">
        ✓ Tagged — credit is pending until purchase.
      </div>
    );
  }

  return (
    <div className="flex gap-2">
      <input
        value={handle}
        onChange={(e) => setHandle(e.target.value)}
        placeholder="Tag who inspired this look (e.g. ravi_streetstyle)"
        className="flex-1 border border-gray-200 rounded-lg px-3 py-2 text-sm outline-none focus:border-myntra-pink"
        onKeyDown={(e) => e.key === "Enter" && submit()}
      />
      <button
        onClick={submit}
        disabled={loading || !handle.trim()}
        className="bg-myntra-pink text-white text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-40"
      >
        {loading ? "…" : "Tag"}
      </button>
    </div>
  );
}
