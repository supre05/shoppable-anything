import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { readSharedImage } from "../components/ShareTargetHandler.jsx";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";

/**
 * Step 2 — Share -> App Receives Image.
 * Landed on via the service worker's redirect after it intercepted the
 * share_target POST. Reads the stashed file back out and forwards it to
 * POST /search, same as a manual upload.
 */
export default function ShareReceive() {
  const [status, setStatus] = useState("Reading shared image…");
  const navigate = useNavigate();
  const { setSearchResults, setDetections } = useUserStore();

  useEffect(() => {
    (async () => {
      const file = await readSharedImage();
      if (!file) {
        setStatus("No shared image found. Try sharing a screenshot again, or upload manually from Home.");
        return;
      }
      setStatus("Matching against the catalog…");
      try {
        const { results, detections } = await api.searchByImage(file);
        setSearchResults(results);
        setDetections(detections);
        navigate("/results", { state: { uploadedImageUrl: URL.createObjectURL(file) } });
      } catch (err) {
        setStatus(`Search failed: ${err.message}`);
      }
    })();
  }, []);

  return (
    <div className="p-6 flex flex-col items-center justify-center min-h-[60vh] text-center">
      <div className="animate-pulse text-myntra-pink font-semibold mb-2">Shoppable Anything</div>
      <p className="text-sm text-myntra-gray">{status}</p>
    </div>
  );
}
