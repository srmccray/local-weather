import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  retries: 0,
  use: { baseURL: "http://localhost:5173", trace: "on-first-retry" },
  projects: [
    { name: "chromium-mobile", use: { ...devices["Pixel 7"] } },
    { name: "chromium-desktop", use: { ...devices["Desktop Chrome"] } },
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
  ],
});
