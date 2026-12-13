import { defineConfig, devices } from "@playwright/test";

/**
 * README screenshots (docs/screenshots/*.png), run by .github/workflows/visual-docs.yml.
 *
 *   npx playwright test -c config/playwright.visual-docs.config.ts
 *
 * DB-free: every /api call is stubbed with fixed demo data and a frozen clock,
 * so output only changes when the UI does. Writes docs/screenshots/*.png.
 * Each shot name passed to shoot() is that shot's stable feature id.
 */
const PORT = 4173;

export default defineConfig({
  testDir: "../frontend/e2e/visual-docs",
  fullyParallel: false,
  workers: 1,
  timeout: 90_000,
  reporter: "list",
  use: { baseURL: `http://localhost:${PORT}` },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "cd ../frontend && npm run build && npm run preview -- --host 127.0.0.1 --port " + PORT + " --strictPort",
    url: `http://127.0.0.1:${PORT}`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
});
