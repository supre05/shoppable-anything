/**
 * Progress bar toward Creator Code (Step 8) or Wrapped (Step 9) unlock.
 */
export default function ThresholdProgress({ label, current, target }) {
  const pct = Math.min(100, Math.round((current / target) * 100));
  return (
    <div className="w-full">
      <div className="flex justify-between text-xs text-myntra-gray mb-1">
        <span>{label}</span>
        <span>{current}/{target}</span>
      </div>
      <div className="w-full h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className="h-full bg-myntra-pink transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
