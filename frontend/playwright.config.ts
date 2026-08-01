import { defineConfig, devices } from "@playwright/test";

// E2E against a running Sutradhar Studio (frontend :3000 proxying backend :8000).
// Run:  make dev  (in one terminal)
//       cd frontend && npx playwright install chromium && npm run e2e
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
