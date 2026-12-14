import { mkdir, writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:3000";
const output = process.env.RETAINIQ_CAPTURE_DIR ?? "test-results/phase-08";
await mkdir(output, { recursive: true });
const software = process.env.PLAYWRIGHT_SOFTWARE_GL === "1";
const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH,
  args: software
    ? ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
    : ["--disable-gpu"],
});
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const samples = [];
  for (const [path, heading, filename] of [
    ["", "Executive Overview", "dashboard-desktop"],
    ["/customers", "Customers", "customers"],
    ["/segments", "Customer Segments", "segments"],
    ["/revenue", "Revenue Intelligence", "revenue"],
    ["/map", "Intelligence Map", "map"],
    ["/simulator", "What-If Simulator", "simulator"],
    ["/retention", "Retention Studio", "retention"],
    ...(process.env.RETAINIQ_CAPTURE_COPILOT === "1"
      ? [["/copilot", "AI Analytics Copilot", "copilot"]]
      : []),
  ]) {
    const start = performance.now();
    await page.goto(baseURL + "/dashboard" + path, { timeout: 65000 });
    await page
      .getByRole("heading", { name: heading, level: 1, exact: true })
      .waitFor({ timeout: 50000 });
    samples.push({
      route: "/dashboard" + path,
      headingVisibleMs: Math.round(performance.now() - start),
    });
    await page.screenshot({ path: output + "/" + filename + ".jpg", quality: 86 });
    if (path === "/customers") {
      await page.locator("tbody .customer-link").first().click();
      await page
        .getByRole("heading", { name: "Customer 360", exact: true })
        .waitFor({ timeout: 40000 });
      await page.screenshot({ path: output + "/customer-360.jpg", quality: 86 });
    }
    if (path === "/map" && software) {
      await page.getByRole("button", { name: "3D view" }).click();
      await page.locator(".map-scene canvas").waitFor({ timeout: 50000 });
      await page.screenshot({ path: output + "/map-3d.jpg", quality: 89 });
    }
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(baseURL + "/dashboard");
  await page
    .getByRole("heading", { name: "Executive Overview", exact: true })
    .waitFor({ timeout: 50000 });
  await page.screenshot({ path: output + "/dashboard-mobile.jpg", quality: 86 });
  await writeFile(
    output + "/dashboard-timings.json",
    JSON.stringify({ browser: browser.version(), samples }, null, 2) + "\n",
  );
} finally {
  await browser.close();
}
