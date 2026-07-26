import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server proxy so the frontend can call /api/* and hit FastAPI on :8000
// without CORS friction during local development.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    allowedHosts: ["unmanned-doornail-rejoicing.ngrok-free.dev"],
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  preview: {
    allowedHosts: ["unmanned-doornail-rejoicing.ngrok-free.dev"],
  },
});