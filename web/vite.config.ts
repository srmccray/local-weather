import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

const api = { target: "http://127.0.0.1:8100", changeOrigin: false };

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": api, "/healthz": api },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test-setup.ts",
    exclude: ["node_modules/**", "e2e/**"],
  },
});
