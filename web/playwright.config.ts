import { defineConfig, devices } from "@playwright/test";

const BUILD_ONLY = /(pwa|budget|perf)\.spec\.ts/;

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  retries: 0,
  use: { baseURL: "http://localhost:5173", trace: "on-first-retry" },
  projects: [
    { name: "chromium-mobile", use: { ...devices["Pixel 7"] }, testIgnore: BUILD_ONLY },
    {
      name: "chromium-desktop",
      use: { ...devices["Desktop Chrome"] },
      testIgnore: BUILD_ONLY,
    },
    // The service worker (TASK-0020) and the budget (TASK-0073) need the production build.
    {
      name: "pwa",
      use: { ...devices["Pixel 7"], baseURL: "http://localhost:4173" },
      testMatch: BUILD_ONLY,
    },
  ],
  webServer: [
    {
      command:
        "uv run --project .. uvicorn composition.app:app --app-dir ../src --host 127.0.0.1 --port 8100",
      url: "http://127.0.0.1:8100/healthz",
      reuseExistingServer: false,
      timeout: 30_000,
      env: { ENVIRONMENT: "test" },
    },
    {
      command: "npm run dev -- --port 5173 --strictPort",
      url: "http://localhost:5173",
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command: "npm run build --silent && npx vite preview --port 4173 --strictPort",
      url: "http://localhost:4173",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
