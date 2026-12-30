import type { Page } from "@playwright/test";
import { readFileSync } from "fs";

// Real payloads from the code (see build_fixtures.py); run history is empty.
export const fixtures: Record<string, unknown> = JSON.parse(
  readFileSync(new URL("./fixtures.json", import.meta.url), "utf-8"),
);

/** Answer every /api call so captures are deterministic and need no backend. */
export async function stubApi(page: Page): Promise<void> {
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path in fixtures) return route.fulfill({ json: fixtures[path] });
    return route.fulfill({ status: 404, json: { detail: `no fixture for ${path}` } });
  });
  await page.addInitScript(() => {
    // The first-visit dialog would cover the shots.
    localStorage.setItem("kryptos-welcome-seen", "1");
    // A connected, quiet log stream: route.fulfill cannot hold a request open.
    class QuietStream {
      static readonly CLOSED = 2;
      readyState = 1;
      onopen: (() => void) | null = null;
      onmessage = null;
      onerror = null;
      constructor() {
        setTimeout(() => this.onopen?.(), 0);
      }
      addEventListener() {}
      close() {}
    }
    window.EventSource = QuietStream as unknown as typeof EventSource;
  });
}
