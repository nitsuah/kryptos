import { defineConfig } from "@playwright/test";
import base from "./playwright.visual-docs.config";

/** Records the launch clip (e2e/launch/launch.spec.ts). Run by hand, not in CI. */
export default defineConfig({
  ...base,
  testDir: "./e2e/launch",
  projects: [{ name: "launch", use: { viewport: { width: 1280, height: 720 } } }],
  use: { ...base.use, video: { mode: "on", size: { width: 1280, height: 720 } } },
});
