import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { cspHeader } from "./csp";

const api = { target: "http://127.0.0.1:8100", changeOrigin: false };
/**
 * Dev only: Vite's own injected tags (the React Refresh preamble, HMR styles) carry this
 * nonce, and the dev policy allows it. The preview server and prod send csp.json exactly.
 */
const DEV_NONCE = "lw-dev-only";

export default defineConfig(({ command }) => ({
  plugins: [react()],
  ...(command === "serve" ? { html: { cspNonce: DEV_NONCE } } : {}),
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
  // Enforced in both servers, whatever csp.json's reportOnly says, so a violation fails e2e.
  preview: {
    port: 4173,
    proxy: { "/api": api, "/healthz": api },
    headers: { "Content-Security-Policy": cspHeader() },
  },
  server: {
    port: 5173,
    proxy: { "/api": api, "/healthz": api },
    headers: {
      "Content-Security-Policy": cspHeader(undefined, {
        "script-src": [`'nonce-${DEV_NONCE}'`],
        "style-src": [`'nonce-${DEV_NONCE}'`],
      }),
    },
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
