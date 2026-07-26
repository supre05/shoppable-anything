import { useEffect, useRef, useState } from "react";
import html2canvas from "html2canvas";
import { useUserStore } from "../state/userStore.jsx";
import { api } from "../api/client.js";
import StyleCircleGraph from "../components/StyleCircleGraph.jsx";
import ThresholdProgress from "../components/ThresholdProgress.jsx";
import DonutChart from "../components/DonutChart.jsx";

/**
 * Step 9 — Myntra Wrapped, Spotify-Wrapped-style recap: a stack of bold,
 * full-bleed gradient "story" cards with oversized numbers, a style-DNA
 * donut, percentile-rank badges, a real vector-space "style drift" reveal,
 * a graph-derived Influence Rank (PageRank over the global tag network),
 * top creator, and the relational Style Circle graph. OR-gate unlock
 * unchanged.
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

function RankBadge({ pct, label }) {
  // pct = percentile, 100 is best. Only show if there's something to brag about.
  if (pct === null || pct === undefined) return null;
  return (
    <div className="rounded-2xl bg-white/15 backdrop-blur p-3 text-center">
      <p className="text-xl font-extrabold leading-none">Top {Math.max(1, 100 - pct)}%</p>
      <p className="text-[10px] text-white/75 mt-1 uppercase tracking-wide">{label}</p>
    </div>
  );
}

export default function Wrapped() {
  const { ensureUser } = useUserStore();
  const [data, setData] = useState(null);
  const [shareStatus, setShareStatus] = useState("idle"); // idle | rendering | shared | downloaded | error
  const cardRef = useRef(null);

  useEffect(() => {
    (async () => {
      const current = await ensureUser();
      if (!current) return;
      const wrapped = await api.getWrapped(current.id);
      setData(wrapped);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleShare() {
    if (!cardRef.current) return;
    setShareStatus("rendering");
    try {
      const canvas = await html2canvas(cardRef.current, {
        useCORS: true,
        backgroundColor: null,
        scale: 2, // sharp on high-DPI phone screens
      });
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      const file = new File([blob], "myntra-wrapped.png", { type: "image/png" });

      // Native share sheet — this is what makes Instagram/WhatsApp/etc.
      // show up as share targets, same as sharing any other photo.
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({
          files: [file],
          title: "My Myntra Wrapped",
          text: "Check out my style year in review 👗✨",
        });
        setShareStatus("shared");
        return;
      }

      // Desktop / unsupported browsers: fall back to a plain download so
      // the user can still manually attach it anywhere.
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "myntra-wrapped.png";
      a.click();
      URL.revokeObjectURL(url);
      setShareStatus("downloaded");
    } catch (err) {
      // AbortError just means the user closed the native share sheet —
      // not a real failure.
      if (err?.name === "AbortError") {
        setShareStatus("idle");
        return;
      }
      console.error("Wrapped share failed:", err);
      setShareStatus("error");
    }
  }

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
  const donutData = (data.top_categories || []).map((c) => ({
    ...c,
    item_type: CATEGORY_LABEL[c.item_type] || c.item_type,
  }));
  const drift = data.style_drift;
  const influence = data.influence;
  const activeMonth = data.most_active_month;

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

        {/* Percentile rank badges — only render the ones worth bragging about */}
        <div className="grid grid-cols-3 gap-2 mt-3">
          <RankBadge pct={data.percentiles?.purchases} label="Shopper" />
          <RankBadge pct={data.percentiles?.tags_given} label="Credit-Giver" />
          {data.percentiles?.verifications_received > 0 && (
            <RankBadge pct={data.percentiles?.verifications_received} label="Inspirer" />
          )}
        </div>
      </div>

      <div className="px-4 -mt-6 space-y-4">
        {/* Style personality reveal */}
        <div className="rounded-3xl bg-gradient-to-br from-indigo-600 to-violet-500 text-white p-6 shadow-lg">
          <p className="text-xs uppercase tracking-widest text-white/70 mb-2">Your style personality</p>
          <p className="text-3xl font-extrabold mb-2">{data.style_personality?.title}</p>
          <p className="text-white/85 text-sm">{data.style_personality?.blurb}</p>
        </div>

        {/* Style DNA donut */}
        {donutData.length > 0 && (
          <div className="rounded-3xl bg-gradient-to-br from-rose-600 to-fuchsia-700 text-white p-6 shadow-lg">
            <p className="text-xs uppercase tracking-widest text-white/70 mb-4">Your Style DNA</p>
            <DonutChart data={donutData} />
          </div>
        )}

        {/* Style drift — real cosine-distance computation, not copywriting */}
        {drift && (
          <div className="rounded-3xl bg-gradient-to-br from-cyan-600 to-blue-700 text-white p-6 shadow-lg">
            <p className="text-xs uppercase tracking-widest text-white/70 mb-2">Your style, then vs now</p>
            <p className="text-3xl font-extrabold mb-1">{drift.label}</p>
            <p className="text-white/85 text-sm mb-3">
              Your taste shifted <span className="font-bold">{drift.drift_pct}%</span> in vector space this year.
            </p>
            {drift.changed_lane && (
              <div className="flex items-center gap-2 text-sm bg-white/10 rounded-xl px-3 py-2 w-fit">
                <span className="capitalize text-white/70">{CATEGORY_LABEL[drift.from_category] || drift.from_category}</span>
                <span>→</span>
                <span className="capitalize font-semibold">{CATEGORY_LABEL[drift.to_category] || drift.to_category}</span>
              </div>
            )}
          </div>
        )}

        {/* Spend + most active month */}
        <div className="rounded-3xl bg-gradient-to-br from-emerald-500 to-teal-500 text-white p-6 shadow-lg">
          <p className="text-xs uppercase tracking-widest text-white/70 mb-1">You invested in your look</p>
          <p className="text-4xl font-extrabold">₹{data.total_spend?.toLocaleString("en-IN")}</p>
          {memberSince && (
            <p className="text-white/80 text-sm mt-1">Styling with us since {memberSince}</p>
          )}
          {activeMonth && (
            <p className="text-white/80 text-sm mt-1">
              Your busiest month: <span className="font-semibold">{activeMonth.label}</span> ({activeMonth.activity_count} moves)
            </p>
          )}
        </div>

        {/* Influence rank — PageRank over the GLOBAL tag graph */}
        {influence && influence.score > 0 && (
          <div className="rounded-3xl bg-gradient-to-br from-amber-500 to-orange-600 text-white p-6 shadow-lg">
            <p className="text-xs uppercase tracking-widest text-white/70 mb-2">Your Influence Rank</p>
            <p className="text-4xl font-extrabold mb-1">
              #{influence.rank}
              <span className="text-lg font-medium text-white/80"> of {influence.out_of}</span>
            </p>
            <p className="text-white/85 text-sm">
              Top {Math.max(1, 100 - influence.percentile)}% network-wide — this counts not just how many people
              you inspired, but how influential the people inspiring <span className="italic">you</span> are, too.
            </p>
          </div>
        )}

        {/* Category breakdown bars (kept alongside donut for at-a-glance detail) */}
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
                      className="h-2 rounded-full"
                      style={{ width: `${c.pct}%`, background: c.color }}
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
            How your fashion identity connects to the people who inspire you. Each node also carries
            a real network influence score (PageRank), which is what powers your Influence Rank above.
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

        {/* Shareable card — a purpose-built condensed summary, not a
            screenshot of the whole scrolling page. This is what actually
            gets rendered to PNG and pushed to the native share sheet. */}
        <div
          ref={cardRef}
          className="rounded-3xl bg-gradient-to-br from-fuchsia-600 via-myntra-pink to-orange-400 text-white p-6"
        >
          <p className="text-xs uppercase tracking-[0.3em] text-white/80 mb-2">Myntra Wrapped · 2026</p>
          <p className="text-2xl font-extrabold mb-1">
            {data.name ? `${data.name}'s` : "My"} Style Personality
          </p>
          <p className="text-3xl font-extrabold mb-1">{data.style_personality?.title}</p>
          <p className="text-white/85 text-sm mb-4">{data.style_personality?.blurb}</p>
          {donutData.length > 0 && <DonutChart data={donutData} />}
          <div className="grid grid-cols-2 gap-3 mt-4">
            <StatTile value={data.purchases_count} label="Buys" />
            <StatTile value={data.unique_creators_tagged} label="Creators tagged" />
          </div>
          {data.most_tagged_creators?.length > 0 && (
            <div className="mt-4">
              <p className="text-white/70 text-[11px] uppercase tracking-widest mb-1.5">
                My muses
              </p>
              <p className="text-white/95 text-sm font-semibold leading-snug">
                {data.most_tagged_creators
                  .slice(0, 3)
                  .map((c) => `@${c.creator_handle}`)
                  .join("  ·  ")}
              </p>
            </div>
          )}
          {influence && influence.score > 0 && (
            <p className="text-white/90 text-sm mt-4">
              Top {Math.max(1, 100 - influence.percentile)}% Influence Rank network-wide
            </p>
          )}
          <p className="text-white/60 text-[10px] mt-4 tracking-wide">shoppable-anything.app</p>
        </div>

        {/* Share */}
        <div className="border-t pt-4">
          <button
            disabled={shareStatus === "rendering"}
            onClick={handleShare}
            className="w-full bg-myntra-dark text-white font-semibold py-3 rounded-xl disabled:opacity-40"
          >
            {shareStatus === "rendering" ? "Preparing your card…" : "Share Wrapped"}
          </button>
          {shareStatus === "shared" && (
            <p className="text-sm text-green-700 bg-green-50 rounded-lg p-3 mt-2">
              Shared! Anyone who sees it can screenshot and share it back into Shop Anything.
            </p>
          )}
          {shareStatus === "downloaded" && (
            <p className="text-sm text-myntra-gray bg-gray-50 rounded-lg p-3 mt-2">
              Saved as an image — native sharing isn't supported on this browser, so attach it
              manually to Instagram/WhatsApp.
            </p>
          )}
          {shareStatus === "error" && (
            <p className="text-sm text-red-700 bg-red-50 rounded-lg p-3 mt-2">
              Something went wrong generating the image. Try again.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}