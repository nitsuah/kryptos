/**
 * The launch clip (12–21 s), recorded from the real app. Not run in CI.
 *
 *   python frontend/e2e/visual-docs/build_fixtures.py   # live ledger counts
 *   cd frontend && npx playwright test -c playwright.launch.config.ts
 *
 * Writes test-results/.../video.webm; convert it with ffmpeg (docs/launch/README.md).
 */
import { test, expect, type Page } from "@playwright/test";
import { stubApi } from "../visual-docs/stub";

test.use({ colorScheme: "dark" });

test("launch", async ({ page }) => {
  await stubApi(page);
  await page.goto("/#k4");
  const cells = page.locator("ul.cm-grid button.cm-cell");
  await expect(cells).toHaveCount(97);

  // 1. The hook, over the app.
  await card(page, "97 letters at CIA headquarters<br>are still unsolved.");
  await page.waitForTimeout(2200);

  // 2. The known words light up one at a time.
  await page.addStyleTag({
    content: `.cm-cell{transition:filter .35s,transform .35s}
      ${[21, 25, 63, 69].map((s) => `.hide-${s}{filter:grayscale(1) brightness(.55)}`).join("")}`,
  });
  const words = [
    [21, 25],
    [25, 34],
    [63, 69],
    [69, 74],
  ];
  await page.evaluate((spans) => {
    const all = document.querySelectorAll("ul.cm-grid button.cm-cell");
    for (const [a, b] of spans) for (let i = a; i < b; i++) all[i].classList.add(`hide-${a}`);
  }, words);
  await card(page, null);
  await caption(page, "Four words are known.");
  for (const [start] of words) {
    await page.waitForTimeout(750);
    await page.evaluate(
      (s) => document.querySelectorAll(`.hide-${s}`).forEach((e) => e.classList.remove(`hide-${s}`)),
      start,
    );
  }
  await page.waitForTimeout(700);

  // 3. K1 decoding: what solved looks like.
  await page.goto("/#lab");
  const decoder = page.locator("section.lab-decoder");
  await decoder.locator('input[type="range"]').fill("60");
  await caption(page, "This is what solved looks like: K1.");
  await decoder.getByRole("button", { name: "Play" }).click();
  await page.waitForTimeout(3500);
  await decoder.getByRole("button", { name: "Skip to end" }).click().catch(() => {});
  await page.waitForTimeout(600);

  // 4. The ledger, with counts from the fixtures built at render time.
  await page.goto("/#ledger");
  await expect(page.locator("section.face.is-active")).toContainText("Monoalphabetic substitution");
  await caption(page, "Every cipher family tried, with its evidence.");
  await page.waitForTimeout(3200);

  // 5. What is still open, then the end card.
  await page.goto("/#k4");
  await expect(page.locator(".ov-open").first()).toBeVisible();
  await caption(page, "What is still open.");
  await page.waitForTimeout(2600);
  await caption(page, null);
  await card(page, "K4 is not solved.<br><span style='color:#ffb454'>kryptos.nitsuah.io</span>");
  await page.waitForTimeout(2200);
});

const card = (page: Page, html: string | null) =>
  overlay(page, "launch-card", html, "inset:0;display:flex;align-items:center;justify-content:center;background:rgba(10,8,16,.94);font-size:44px");

const caption = (page: Page, html: string | null) =>
  overlay(page, "launch-caption", html, "left:50%;bottom:62px;transform:translateX(-50%);padding:12px 26px;background:#ffb454;color:#14101c;border-radius:8px;font-size:28px;white-space:nowrap");

async function overlay(page: Page, id: string, html: string | null, style: string) {
  await page.evaluate(
    ([id, html, style]) => {
      document.getElementById(id!)?.remove();
      if (!html) return;
      const el = document.createElement("div");
      el.id = id!;
      el.style.cssText = `position:fixed;z-index:9999;color:#fff;font-family:system-ui,sans-serif;font-weight:600;text-align:center;line-height:1.5;${style}`;
      el.innerHTML = `<div>${html}</div>`;
      document.body.appendChild(el);
    },
    [id, html, style],
  );
}
