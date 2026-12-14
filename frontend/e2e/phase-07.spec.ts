import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("homepage primary actions, public routes, and current navigation", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("See the signals.");
  await page.getByRole("link", { name: "Discover the platform" }).click();
  await expect(page).toHaveURL(/#platform$/);
  for (const [label, route] of [
    ["Platform", "platform"],
    ["Intelligence", "intelligence"],
    ["Use Cases", "use-cases"],
    ["Pricing", "pricing"],
    ["Resources", "resources"],
    ["Sign in", "sign-in"],
  ]) {
    await page
      .getByRole("navigation", { name: "Primary" })
      .getByRole("link", { name: label, exact: true })
      .click();
    await expect(page).toHaveURL(new RegExp(`/${route}$`));
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  }
  await page.getByRole("link", { name: "Explore live demo" }).click();
  await expect(page).toHaveURL(/\/demo$/);
});

test("mobile menu handles touch, escape and desktop-width changes", async ({
  browser,
  baseURL,
}) => {
  const context = await browser.newContext({
    baseURL,
    viewport: { width: 390, height: 844 },
    hasTouch: true,
    isMobile: true,
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  await page.goto("/");
  const menu = page.getByRole("button", { name: "Open navigation" });
  await menu.tap();
  await expect(page.getByRole("button", { name: "Close navigation" })).toHaveAttribute(
    "aria-expanded",
    "true",
  );
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await menu.tap();
  await page.locator("#mobile-nav").getByRole("link", { name: "Pricing" }).tap();
  await expect(page).toHaveURL(/\/pricing$/);
  await expect(page.locator("#mobile-nav")).toBeHidden();
  await expect(page.getByRole("heading", { name: "Start by exploring." })).toBeVisible();
  await context.close();
});

test("responsive widths have no horizontal overflow", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const path of ["/", "/pricing", "/demo"]) {
    await page.goto(path);
    for (const width of [320, 375, 390, 768, 1024, 1280, 1440, 1920]) {
      await page.setViewportSize({ width, height: 860 });
      const dimensions = await page.evaluate(() => ({
        scroll: document.documentElement.scrollWidth,
        client: document.documentElement.clientWidth,
      }));
      expect(dimensions.scroll, `${path} at ${width}px`).toBeLessThanOrEqual(dimensions.client + 1);
    }
  }
});

test("reduced motion and browser WebGL fallback keep the SVG and navigation available", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator(".hero-art")).toHaveAttribute("data-renderer", "static");
  await expect(page.locator("canvas")).toHaveCount(0);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
      apply: (fn, receiver, args: unknown[]) =>
        /^webgl/.test(String(args[0])) ? null : Reflect.apply(fn, receiver, args),
    });
  });
  await page.reload();
  await expect(page.locator(".hero-art")).toHaveAttribute("data-renderer", "static");
  await expect(page.locator(".art-poster")).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Explore live demo" }).first()).toBeVisible();
});

test("keyboard tabs, loading, upstream error, empty, and retry", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  let release = () => {};
  const pending = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/public/preview/overview?**", async (route) => {
    await pending;
    await route.fulfill({ json: { error: "Fixture benchmark unavailable." }, status: 503 });
  });
  await page.goto("/demo");
  await expect(page.getByText("Loading benchmark data…")).toBeVisible();
  release();
  await expect(page.getByText("Fixture benchmark unavailable.")).toBeVisible();
  await page.unroute("**/api/public/preview/overview?**");
  await page.route("**/api/public/preview/**", (route) =>
    route.fulfill({ json: { preview: null } }),
  );
  await page.getByRole("button", { name: "Retry preview" }).click();
  await expect(page.getByText("No benchmark records are available for this view.")).toBeVisible();
  const overview = page.getByRole("tab", { name: "Overview" });
  await overview.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Prediction" })).toBeFocused();
  await expect(page.getByRole("tab", { name: "Prediction" })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await page.keyboard.press("End");
  await expect(page.getByRole("tab", { name: "Retention" })).toBeFocused();
});

test("public benchmark cards use live model, projections, profiles and scenarios", async ({
  page,
  request,
}) => {
  test.skip(
    process.env.PLAYWRIGHT_LIVE_DEMO !== "1",
    "Run against the configured Phase 6 benchmark API.",
  );
  test.setTimeout(150_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  const [overview] = await Promise.all([
    page.waitForResponse(
      (response) => response.url().includes("/api/public/preview/overview") && response.ok(),
    ),
    page.goto("/demo"),
  ]);
  await expect(page.getByText("Benchmark customers", { exact: true })).toBeVisible();
  expect(overview.ok()).toBeTruthy();
  const { preview } = await overview.json();
  expect(preview.customers).toBeGreaterThan(0);
  await expect(
    page.getByText(new Intl.NumberFormat("en-US").format(preview.customers), { exact: true }),
  ).toBeVisible();
  await page.getByRole("tab", { name: "Explainability" }).click();
  await expect(
    page.getByRole("heading", { name: "Largest contributions to the raw score" }),
  ).toBeVisible();
  await page.getByRole("tab", { name: "Prediction" }).click();
  await expect(page.getByText("Calibrated churn propensity", { exact: true })).toBeVisible();
  await page.getByLabel("Contract").selectOption("Two year");
  await Promise.all([
    page.waitForResponse((response) => response.url().includes("Two+year") && response.ok()),
    page.getByRole("button", { name: "Update score" }).click(),
  ]);
  await page.getByRole("tab", { name: "Segments" }).click();
  await expect(page.getByRole("img", { name: /PCA component one/ })).toBeVisible();
  await page.getByLabel("Sample customer").selectOption({ index: 1 });
  await page.getByRole("button", { name: "Open profile" }).click();
  await expect(page.getByText("Model propensity", { exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Exposure" }).click();
  await expect(page.getByRole("heading", { name: "Exposure by segment" })).toBeVisible();
  await page.getByRole("tab", { name: "Retention" }).click();
  await expect(page.getByText("Modeled net benefit", { exact: true })).toBeVisible();
  await page.getByLabel("Budget (units)").fill("0");
  await page.getByRole("button", { name: "Run scenario" }).click();
  await expect(page.getByText("Budget 0 units", { exact: true })).toBeVisible();
  expect((await request.get("/api/public/preview/plan?budget=999999")).status()).toBe(400);
  expect((await request.get("/api/public/preview/workspace")).status()).toBe(404);
});

test("homepage and demo have no WCAG A/AA automated findings", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  test.setTimeout(120_000);
  for (const path of ["/", "/demo", "/pricing"]) {
    await page.goto(path);
    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22a", "wcag22aa"])
      .analyze();
    expect(
      results.violations.map(({ id, nodes }) => ({ id, nodes: nodes.map((node) => node.target) })),
    ).toEqual([]);
  }
});

test("active WebGL tier handles mouse controls, context loss, and touch scrolling", async ({
  page,
  browser,
  baseURL,
}) => {
  test.skip(
    process.env.PLAYWRIGHT_SOFTWARE_GL !== "1",
    "Set PLAYWRIGHT_SOFTWARE_GL=1 for the reproducible software WebGL check.",
  );
  test.setTimeout(150_000);
  await page.goto("/");
  const enable = page.getByRole("button", { name: "Enable 3D artwork" });
  await expect(enable).toBeVisible({ timeout: 60000 });
  await expect(page.locator(".hero-art")).toHaveAttribute("data-renderer", "static");
  await enable.click();
  await expect(page.locator(".hero-art")).toHaveAttribute("data-renderer", "webgl", {
    timeout: 60000,
  });
  const canvas = page.locator(".art-canvas canvas");
  const bounds = await canvas.boundingBox();
  if (!bounds) throw new Error("The canvas has no bounds.");
  const x = bounds.x + bounds.width * 0.75;
  const y = bounds.y + bounds.height * 0.45;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x - 80, y, { steps: 4 });
  await page.mouse.up();
  await page.getByRole("button", { name: "Pause hero animation" }).click();
  await expect(page.getByRole("button", { name: "Play hero animation" })).toBeVisible();
  await canvas.evaluate((element: HTMLCanvasElement) =>
    element.getContext("webgl2")?.getExtension("WEBGL_lose_context")?.loseContext(),
  );
  await expect(page.locator(".hero-art")).toHaveAttribute("data-renderer", "static");
  await expect(page.getByRole("link", { name: "Explore live demo" }).first()).toBeVisible();

  await page.close();

  const mobile = await browser.newContext({
    baseURL,
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
  });
  const phone = await mobile.newPage();
  await phone.goto("/");
  const mobileEnable = phone.getByRole("button", { name: "Enable 3D artwork" });
  await expect(mobileEnable).toBeVisible({ timeout: 60000 });
  await mobileEnable.tap();
  const art = phone.locator(".hero-art");
  await expect(art).toHaveAttribute("data-renderer", "webgl", { timeout: 60000 });
  const start = await art.boundingBox();
  if (!start) throw new Error("The mobile poster has no bounds.");
  const cdp = await mobile.newCDPSession(phone);
  const points = (y: number) => [{ x: Math.round(start.x + start.width / 2), y: Math.round(y) }];
  const lower = Math.min(start.y + start.height * 0.75, 795);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: points(lower) });
  for (const offset of [30, 90, 150]) {
    await cdp.send("Input.dispatchTouchEvent", {
      type: "touchMove",
      touchPoints: points(lower - offset),
    });
  }
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await expect.poll(() => phone.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  await mobile.close();
});
