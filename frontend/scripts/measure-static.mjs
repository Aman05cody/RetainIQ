import { mkdir, writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const output = process.env.RETAINIQ_CAPTURE_DIR ?? "test-results/phase-07";
const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:3000";
await mkdir(output, { recursive: true });

const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH,
  args: ["--disable-gpu", "--disable-webgl"],
});

try {
  const results = [];
  for (const [width, height, image] of [
    [1440, 950, "desktop-static"],
    [390, 844, "mobile-home"],
  ]) {
    const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
    await page.addInitScript(() => {
      window.retentionMetric = { lcp: [], layoutShifts: [] };
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          window.retentionMetric.lcp.push({
            ms: entry.startTime,
            element: entry.element?.tagName,
            url: entry.url,
          });
        }
      }).observe({ type: "largest-contentful-paint", buffered: true });
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.hadRecentInput) continue;
          window.retentionMetric.layoutShifts.push({
            value: entry.value,
            elements: entry.sources.map(({ node }) => node?.className ?? node?.nodeName),
          });
        }
      }).observe({ type: "layout-shift", buffered: true });
    });
    await page.goto(baseURL, { timeout: 60000 });
    await page.waitForFunction(
      () =>
        performance
          .getEntriesByType("resource")
          .some((entry) => entry.name.endsWith("/continuum.webp")),
      undefined,
      { timeout: 40000 },
    );
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: `${output}/${image}.jpg`, quality: 88 });
    const metrics = await page.evaluate(() => {
      const poster = performance
        .getEntriesByType("resource")
        .find((entry) => entry.name.endsWith("/continuum.webp"));
      return {
        lcp: window.retentionMetric.lcp.at(-1),
        cls: window.retentionMetric.layoutShifts.reduce((sum, entry) => sum + entry.value, 0),
        posterTransferredBytes: poster.transferSize,
        posterFetchMs: poster.duration,
        renderer: document.querySelector(".hero-art").dataset.renderer,
        layoutShifts: window.retentionMetric.layoutShifts,
      };
    });
    results.push({ viewport: [width, height], ...metrics });
    await page.close();
  }
  await writeFile(
    `${output}/static-browser-run.json`,
    JSON.stringify({ browser: browser.version(), results }, null, 2) + "\n",
  );
  console.log(JSON.stringify(results, null, 2));
} finally {
  await browser.close();
}
