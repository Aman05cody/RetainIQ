import { mkdir, writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:3000";
const output = process.env.RETAINIQ_CAPTURE_DIR ?? "test-results/phase-07";
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH,
  args: process.env.PLAYWRIGHT_SOFTWARE_GL
    ? ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
    : [],
});
try {
  const context = await browser.newContext({ baseURL, viewport: { width: 1440, height: 950 } });
  await context.addInitScript(() => {
    window.retentionTiming = { lcpMs: null, cls: 0 };
    new PerformanceObserver((list) => {
      const last = list.getEntries().at(-1);
      if (last) window.retentionTiming.lcpMs = last.startTime;
    }).observe({ type: "largest-contentful-paint", buffered: true });
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) window.retentionTiming.cls += entry.value;
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  const page = await context.newPage();
  await page.goto("/", { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  const allow3D = page.getByRole("button", { name: "Enable 3D artwork" });
  if (process.env.PLAYWRIGHT_SOFTWARE_GL) await allow3D.waitFor({ timeout: 60000 });
  await page.waitForFunction(() => window.retentionTiming.lcpMs !== null, undefined, {
    timeout: 30000,
  });
  const baseline = await page.evaluate(() => ({
    ...window.retentionTiming,
    jsTransferredBytes: performance
      .getEntriesByType("resource")
      .filter((entry) => entry.name.includes("/_next/static/") && entry.name.includes(".js"))
      .reduce((bytes, entry) => bytes + entry.transferSize, 0),
    renderer: document.querySelector(".hero-art").dataset.renderer,
  }));
  if (await allow3D.isVisible()) await allow3D.click();
  await page.locator(".hero-art[data-renderer=webgl]").waitFor({ timeout: 60000 });
  const graphics = await page.evaluate(async () => {
    const timings = [];
    await new Promise((resolve) => {
      let last = 0;
      let frame = 0;
      const timer = setTimeout(() => {
        cancelAnimationFrame(frame);
        resolve();
      }, 12000);
      const sample = (now) => {
        if (last) timings.push(now - last);
        last = now;
        if (timings.length >= 36) {
          clearTimeout(timer);
          resolve();
        } else frame = requestAnimationFrame(sample);
      };
      frame = requestAnimationFrame(sample);
    });
    timings.sort((a, b) => a - b);
    const assets = performance
      .getEntriesByType("resource")
      .filter((entry) => entry.name.includes("/_next/static/") && entry.name.includes(".js"));
    return {
      framesMeasured: timings.length,
      rafMedianMs: timings[Math.floor(timings.length / 2)] ?? null,
      rafP95Ms: timings[Math.floor(timings.length * 0.95)] ?? null,
      jsDecodedBytes: assets.reduce((bytes, entry) => bytes + entry.decodedBodySize, 0),
      jsTransferredBytes: assets.reduce((bytes, entry) => bytes + entry.transferSize, 0),
      renderer: document.querySelector(".hero-art").dataset.renderer,
      graphicsTier: document.querySelector(".hero-art").dataset.graphicsTier,
    };
  });
  const performance = { baseline, graphics };
  await writeFile(
    output + "/performance.json",
    JSON.stringify({ browser: browser.version(), viewport: "1440×950", ...performance }, null, 2) +
      "\n",
  );
  await page.getByRole("button", { name: "Pause hero animation" }).click();
  await page.screenshot({ path: output + "/desktop-home.jpg", quality: 88 });
  await page.locator(".hero").screenshot({ path: output + "/hero.jpg", quality: 88 });

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.locator(".showcase").scrollIntoViewIfNeeded();
  await page.getByText("Benchmark customers", { exact: true }).waitFor({ timeout: 60000 });
  const cropStyle = await page.addStyleTag({
    content: ".site-header { position: relative !important }",
  });
  await page.locator(".showcase").screenshot({ path: output + "/showcase.jpg", quality: 86 });
  for (const [tab, file, marker] of [
    ["Explainability", "shap", "Largest contributions to the raw score"],
    ["Segments", "segments", "Sample customer"],
    ["Exposure", "exposure", "Exposure by segment"],
    ["Retention", "retention", "Modeled net benefit"],
  ]) {
    await page.getByRole("tab", { name: tab }).click();
    const ready =
      tab === "Segments" ? page.getByLabel(marker) : page.getByText(marker, { exact: true });
    await ready.waitFor({ timeout: 60000 });
    await page.locator(".showcase").screenshot({ path: `${output}/${file}.jpg`, quality: 86 });
  }
  await cropStyle.evaluate((element) => element.remove());
  await page.getByRole("tab", { name: "Overview" }).click();
  await page.getByText("Benchmark customers", { exact: true }).waitFor({ timeout: 60000 });
  await page.evaluate(() => scrollTo(0, 0));
  await page.screenshot({ path: output + "/desktop-page.jpg", quality: 84, fullPage: true });
  await page.goto("/pricing");
  await page.screenshot({ path: output + "/pricing.jpg", quality: 86 });
  await page.goto("/demo");
  await page.getByText("Benchmark customers", { exact: true }).waitFor({ timeout: 60000 });
  await page.screenshot({ path: output + "/demo.jpg", quality: 86 });
  const mobile = await browser.newContext({
    baseURL,
    viewport: { width: 390, height: 844 },
    reducedMotion: "reduce",
    isMobile: true,
    hasTouch: true,
  });
  const phone = await mobile.newPage();
  await phone.goto("/");
  await phone.evaluate(() => document.fonts.ready);
  await phone.screenshot({ path: output + "/mobile-home.jpg", quality: 88 });
  await phone.locator(".showcase").scrollIntoViewIfNeeded();
  await phone.getByText("Benchmark customers", { exact: true }).waitFor({ timeout: 60000 });
  await phone.evaluate(() => scrollTo(0, 0));
  await phone.screenshot({ path: output + "/mobile-page.jpg", quality: 84, fullPage: true });
  await phone.getByRole("button", { name: "Open navigation" }).tap();
  await phone.screenshot({ path: output + "/mobile-navigation.jpg", quality: 88 });
  console.log(performance);
} finally {
  await browser.close();
}
