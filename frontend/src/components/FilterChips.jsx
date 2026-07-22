/**
 * Item-type facet chips (Step 4). Filtering is client-side on the
 * already-returned result set — no additional backend call.
 */
export default function FilterChips({ activeType, onChange, availableTypes }) {
  const chips = ["all", ...availableTypes];
  return (
    <div className="flex gap-2 overflow-x-auto py-2">
      {chips.map((type) => (
        <button
          key={type}
          onClick={() => onChange(type)}
          className={`whitespace-nowrap px-3 py-1.5 rounded-full text-sm border ${
            activeType === type
              ? "bg-myntra-pink text-white border-myntra-pink"
              : "bg-white text-myntra-dark border-gray-200"
          }`}
        >
          {type === "all" ? "All" : type[0].toUpperCase() + type.slice(1)}
        </button>
      ))}
    </div>
  );
}
