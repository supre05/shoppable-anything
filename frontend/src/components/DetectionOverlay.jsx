/**
 * Renders the garment labels returned by POST /search
 * ("detected: top, bag") as chips below the uploaded screenshot.
 *
 * Labels now come from real OWL-ViT bounding-box detection on the backend
 * (see backend/detection.py) — each label corresponds to an actual cropped
 * region of the photo that was searched independently, not a whole-image
 * guess. Chips are still rendered as a strip rather than positioned boxes
 * on top of the image; wiring in the real box coordinates client-side is a
 * possible follow-up but not required for correctness.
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
