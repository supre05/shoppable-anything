import { useEffect, useState } from "react";
import { useUserStore } from "../state/userStore.jsx";
import { api } from "../api/client.js";
import StyleCircleGraph from "../components/StyleCircleGraph.jsx";
import ThresholdProgress from "../components/ThresholdProgress.jsx";

/**
 * Step 9 — Myntra Wrapped, redesigned as a Spotify-Wrapped-style recap:
 * a stack of bold, full-bleed gradient "story" cards with oversized numbers,
 * a style-personality reveal, category breakdown, top creator, and the
 * relational Style Circle graph. OR-gate unlock is unchanged.
 */

const CATEGORY_LABEL = {
  top: "Tops",
  bottom: "Bottoms",
  dress: "Dresses",
  shoes: "Shoes",
  bag: "Bags",
};

function StatTile({ value, label }) {
  return (
    <div className="rounded-2xl bg-white/15 backdrop-blur p-4 text-center">
      <p className="text-3xl font-extrabold leading-none">{value}</p>
      <p className="text-xs text-white/80 mt-1">{label}</p>
    </div>
  );
}

export default function Wrapped() {
  const { ensureUser } = useUserStore();
  const [data, setData] = useState(null);
  const [shareOptIn, setShareOptIn] = useState(false);
  const [shared, setShared] = useState(false);

  useEffect(() => {
    (async () => {
      const current = await ensureUser();
      if (!current) return;
      const wrapped = await api.getWrapped(current.id);
      setData(wrapped);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!data) return <p className="p-4 text-sm text-myntra-gray">Loading your Wrapped…</p>;

  if (!data.unlocked) {
    return (
      <div className="p-4">
        <h1 className="font-semibold text-lg mb-3">Your Wrapped is almost ready</h1>
        <div className="space-y-3">
          <ThresholdProgress label="Purchases" current={data.purchases_count} target={2} />
          <ThresholdProgress label="Tags given" current={data.tags_given_count} target={2} />
          <ThresholdProgress label="Verifications received" current={data.verifications_received_count} target={1} />
        </div>
        <p className="text-xs text-myntra-gray mt-3">Cross any one of these to unlock.</p>
      </div>
    );
  }

  const memberSince = data.first_activity ? String(data.first_activity).slice(0, 10) : null;
  const maxCat = Math.max(1, ...(data.top_categories || []).map((c) => c.cnt));

  return (
    <div className="pb-8">
      {/* Hero */}
      <div className="bg-gradient-to-br from-fuchsia-600 via-myntra-pink to-orange-400 text-white px-5 pt-8 pb-10 rounded-b-3xl">
        <p className="text-xs uppercase tracking-[0.3em] text-white/80 mb-2">Myntra Wrapped · 2026</p>
        <h1 className="text-4xl font-extrabold leading-tight mb-1">
          {data.name ? `${data.name}'s` : "Your"} Style Wrapped
        </h1>
        <p className="text-white/85 text-sm">A year of the fits that made you, you.</p>

        <div className="grid grid-cols-2 gap-3 mt-6">
          <StatTile value={data.purchases_count} label="Buys" />
          <StatTile value={data.tags_given_count} label="Credits given" />
          <StatTile value={data.unique_creators_tagged} label="Creators tagged" />
          <StatTile value={data.verifications_received_count} label="Times you inspired someone" />
        </div>
      </div>

      <div className="px-4 -mt-6 space-y-4">
        {/* Style personality reveal */}
        <div className="rounded-3xl bg-gradient-to-br from-indigo-600 to-violet-500 text-white p-6 shadow-lg">
          <p className="text-xs uppercase tracking-widest text-white/70 mb-2">Your style personality</p>
          <p className="text-3xl font-extrabold mb-2">{data.style_personality?.title}</p>
          <p className="text-white/85 text-sm">{data.style_personality?.blurb}</p>
        </div>

        {/* Spend */}
        <div className="rounded-3xl bg-gradient-to-br from-emerald-500 to-teal-500 text-white p-6 shadow-lg">
          <p className="text-xs uppercase tracking-widest text-white/70 mb-1">You invested in your look</p>
          <p className="text-4xl font-extrabold">₹{data.total_spend?.toLocaleString("en-IN")}</p>
          {memberSince && (
            <p className="text-white/80 text-sm mt-1">Styling with us since {memberSince}</p>
          )}
        </div>

        {/* Category breakdown */}
        {data.top_categories?.length > 0 && (
          <div className="rounded-3xl bg-myntra-dark text-white p-6 shadow-lg">
            <p className="text-xs uppercase tracking-widest text-white/60 mb-3">What you shopped most</p>
            <div className="space-y-3">
              {data.top_categories.map((c) => (
                <div key={c.item_type}>
                  <div className="flex justify-between text-sm mb-1">
                    <span>{CATEGORY_LABEL[c.item_type] || c.item_type}</span>
                    <span className="text-white/70">{c.cnt}</span>
                  </div>
                  <div className="h-2 rounded-full bg-white/15">
                    <div
                      className="h-2 rounded-full bg-myntra-pink"
                      style={{ width: `${(c.cnt / maxCat) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Top creators, ranked */}
        {data.most_tagged_creators?.length > 0 && (
          <div className="rounded-3xl bg-gradient-to-br from-myntra-pink to-rose-500 text-white p-6 shadow-lg">
            <p className="text-xs uppercase tracking-widest text-white/75 mb-2">Your muses this year</p>
            <p className="text-3xl font-extrabold mb-3">@{data.top_creator}</p>
            {data.most_tagged_creators.length > 1 && (
              <div className="space-y-2">
                {data.most_tagged_creators.map((c, i) => (
                  <div key={c.creator_handle} className="flex items-center justify-between text-sm">
                    <span className="text-white/90">
                      <span className="text-white/60 mr-2">#{i + 1}</span>@{c.creator_handle}
                    </span>
                    <span className="text-white/70">{c.cnt} tag{c.cnt === 1 ? "" : "s"}</span>
                  </div>
                ))}
              </div>
            )}
            <p className="text-white/85 text-xs mt-3">
              The creators who inspired your looks the most this year.
            </p>
          </div>
        )}

        {/* Style circle */}
        <div className="rounded-3xl border border-gray-100 p-5 shadow-sm">
          <p className="text-sm font-semibold mb-1">Your Style Circle</p>
          <p className="text-xs text-myntra-gray mb-3">
            How your fashion identity connects to the people who inspire you.
          </p>
          <StyleCircleGraph nodes={data.style_circle_nodes} edges={data.style_circle_edges} />
          <div className="flex items-center gap-4 mt-3 text-xs text-myntra-gray">
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full inline-block" style={{ background: "#FF3F6C" }} />
              You
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full inline-block" style={{ background: "#282C3F" }} />
              Creators you tagged
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full inline-block" style={{ background: "#94969F" }} />
              People who tagged you
            </span>
          </div>
        </div>

        {/* Share */}
        {!shared ? (
          <div className="border-t pt-4">
            <label className="flex items-center gap-2 text-sm mb-2">
              <input type="checkbox" checked={shareOptIn} onChange={(e) => setShareOptIn(e.target.checked)} />
              I want to share my Wrapped card publicly
            </label>
            <button
              disabled={!shareOptIn}
              onClick={() => setShared(true)}
              className="w-full bg-myntra-dark text-white font-semibold py-3 rounded-xl disabled:opacity-40"
            >
              Share Wrapped
            </button>
          </div>
        ) : (
          <p className="text-sm text-green-700 bg-green-50 rounded-lg p-3">
            Shared! Others can now screenshot your card — closing the loop back to Shop Anything.
          </p>
        )}
      </div>
    </div>
  );
}