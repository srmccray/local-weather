import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

const api = { target: "http://127.0.0.1:8100", changeOrigin: false };

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // The service worker (TASK-0020) is a second input emitted unhashed at /sw.js, so its scope
  // is the whole site. Its cache is named for the build, so each deploy replaces the shell.
  define: {
    __BUILD_ID__: JSON.stringify(Date.now().toString(36)),
    __SERVICE_WORKER__: JSON.stringify(command === "build"),
  },
  build: {
    rollupOptions: {
      input: { main: "index.html", sw: "src/offline/sw.ts" },
      output: {
        entryFileNames: (chunk) => (chunk.name === "sw" ? "sw.js" : "assets/[name]-[hash].js"),
      },
    },
  },
  preview: { port: 4173, proxy: { "/api": api, "/healthz": api } },
  server: {
    port: 5173,
    proxy: { "/api": api, "/healthz": api },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test-setup.ts",
    exclude: ["node_modules/**", "e2e/**"],
    // Stylesheets imported with ?raw are read as text by the token and motion lints.
    css: { include: [/\.css\?raw$/] },
  },
}));
