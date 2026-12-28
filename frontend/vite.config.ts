import { fileURLToPath, URL } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// With VITE_API_BASE_URL=/ the app calls /api on its own address and these servers pass it on.
const API_PROXY = { "/api": { target: "http://localhost:8000", changeOrigin: true } };

// Environment variables are read from the repository root .env (one file for the whole repo).
export default defineConfig({
  plugins: [react()],
  envDir: "..",
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: { port: 5173, strictPort: true, proxy: API_PROXY },
  // `npm run preview` (scripts\share-on-network.cmd) serves the built app to teammates on the same
  // network or VPN. API calls go through this address to the backend, which stays on localhost.
  preview: { port: 4173, strictPort: true, proxy: API_PROXY },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
