import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";

/**
 * "Shop Anything" — Instagram-style capture screen.
 * Live camera preview fills the screen; a big shutter button captures a
 * frame, and a gallery thumbnail in the bottom-left corner lets you pick an
 * existing photo instead. Either way the image is sent to CLIP (/search),
 * which breaks the outfit into detected pieces and returns relevant products.
 */
export default function ShopAnything() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const galleryRef = useRef(null);
  const navigate = useNavigate();
  const { setSearchResults, setDetections } = useUserStore();

  const [facing, setFacing] = useState("environment");
  const [camError, setCamError] = useState(null);
  const [busy, setBusy] = useState(false);

  const stopStream = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  };

  const startCamera = async (mode) => {
    stopStream();
    setCamError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: mode },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play().catch(() => {});
      }
    } catch (err) {
      setCamError(
        "Camera unavailable — use the gallery button to pick a photo instead."
      );
    }
  };

  useEffect(() => {
    startCamera(facing);
    return stopStream;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [facing]);

  const runSearch = async (fileOrBlob, previewUrl) => {
    setBusy(true);
    try {
      const { results, detections } = await api.searchByImage(fileOrBlob);
      setSearchResults(results);
      setDetections(detections);
      stopStream();
      navigate("/results", { state: { uploadedImageUrl: previewUrl, fromCamera: true } });
    } catch (err) {
      alert(`Search failed: ${err.message}`);
      setBusy(false);
    }
  };

  const capture = async () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
        runSearch(file, URL.createObjectURL(blob));
      },
      "image/jpeg",
      0.92
    );
  };

  const pickFromGallery = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    runSearch(file, URL.createObjectURL(file));
  };

  return (
    <div className="relative bg-black" style={{ height: "calc(100vh - 57px)" }}>
      {/* Live camera preview */}
      <video
        ref={videoRef}
        playsInline
        muted
        className="w-full h-full object-cover"
      />

      {/* Top hint */}
      <div className="absolute top-3 left-0 right-0 text-center pointer-events-none">
        <span className="bg-black/50 text-white text-xs px-3 py-1 rounded-full">
          Point at an outfit — we'll find every piece
        </span>
      </div>

      {camError && (
        <div className="absolute top-14 left-4 right-4 bg-black/70 text-white text-sm rounded-lg px-3 py-2 text-center">
          {camError}
        </div>
      )}

      {busy && (
        <div className="absolute inset-0 bg-black/60 flex items-center justify-center">
          <p className="text-white font-medium">Analyzing the look…</p>
        </div>
      )}

      {/* Bottom controls */}
      <div className="absolute bottom-6 left-0 right-0 flex items-center justify-between px-8">
        {/* Gallery (Instagram-style corner) */}
        <button
          onClick={() => galleryRef.current?.click()}
          className="w-12 h-12 rounded-lg bg-white/20 border border-white/60 flex items-center justify-center backdrop-blur"
          aria-label="Choose from gallery"
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <circle cx="8.5" cy="8.5" r="1.5" fill="white" />
            <path d="M21 15l-5-5L5 21" />
          </svg>
        </button>
        <input
          ref={galleryRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={pickFromGallery}
        />

        {/* Shutter */}
        <button
          onClick={capture}
          disabled={busy}
          aria-label="Capture"
          className="w-18 h-18 rounded-full border-4 border-white p-1 disabled:opacity-50"
          style={{ width: 72, height: 72 }}
        >
          <span className="block w-full h-full rounded-full bg-white" />
        </button>

        {/* Flip camera */}
        <button
          onClick={() => setFacing((f) => (f === "environment" ? "user" : "environment"))}
          className="w-12 h-12 rounded-full bg-white/20 border border-white/60 flex items-center justify-center backdrop-blur"
          aria-label="Flip camera"
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
            <path d="M23 4v6h-6M1 20v-6h6" />
            <path d="M3.51 9a9 9 0 0114.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0020.49 15" />
          </svg>
        </button>
      </div>
    </div>
  );
}
