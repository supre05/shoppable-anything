/**
 * Renders the zero-shot item-type labels returned by POST /search
 * ("detected: top, bag") as chips over the uploaded screenshot.
 *
 * Simplification vs. spec: true bounding-box regions require a real
 * object detector; here CLIP zero-shot classification labels the whole
 * image, so chips are shown as a strip below the image rather than
 * positioned boxes on top of specific regions.
 */
export default function DetectionOverlay({ imageSrc, detections }) {
  return (
    <div className="rounded-xl overflow-hidden border border-gray-100">
      <img src={imageSrc} alt="uploaded" className="w-full object-cover max-h-72" />
      {detections?.length > 0 && (
        <div className="flex gap-2 p-2 bg-gray-50">
          <span className="text-xs text-myntra-gray self-center">Detected:</span>
          {detections.map((d) => (
            <span
              key={d.label}
              className="text-xs bg-myntra-dark text-white px-2 py-0.5 rounded-full"
            >
              {d.label} · {Math.round(d.score * 100)}%
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
