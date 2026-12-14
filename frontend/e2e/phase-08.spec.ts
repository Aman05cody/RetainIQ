import { expect, test } from "@playwright/test";

test("private routes require sign in and public dashboard is scoped", async ({ page }) => {
  await page.goto("/workspace/customers");
  await expect(page).toHaveURL(/\/workspace-login/);
  await expect(page.getByRole("heading", { name: "Workspace sign in" })).toBeVisible();
  await page.goto("/dashboard/datasets");
  await expect(
    page.getByText("The public dashboard uses the read-only IBM Telco benchmark.", {
      exact: false,
    }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Queue import" })).toHaveCount(0);
});

test("live dashboard, filtered customers, profile and model prediction", async ({ page }) => {
  test.skip(process.env.PLAYWRIGHT_LIVE_DEMO !== "1", "Requires the local benchmark API.");
  test.setTimeout(150_000);
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Executive Overview" })).toBeVisible({
    timeout: 30000,
  });
  await expect(page.getByText("7,043", { exact: true }).first()).toBeVisible();
  await page.getByRole("link", { name: "Customers", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Customer directory" })).toBeVisible();
  await page.getByRole("combobox", { name: "Risk", exact: true }).selectOption("critical");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page).toHaveURL(/risk_category=critical/);
  await expect(page.locator("tbody").getByText("critical", { exact: true }).first()).toBeVisible();
  await page.locator("tbody .customer-link").first().click();
  await expect(page.getByRole("heading", { name: "Customer 360" })).toBeVisible();
  await page.getByRole("link", { name: "Predictions", exact: true }).click();
  await page.getByRole("button", { name: "Calculate prediction" }).click();
  await expect(page.getByText("Calibrated propensity", { exact: true })).toBeVisible();
  for (const name of [
    "Customer Segments",
    "Revenue Intelligence",
    "Model Intelligence",
    "Reports",
  ]) {
    await page.getByRole("link", { name, exact: true }).click();
    await expect(page.getByRole("heading", { name, level: 1, exact: true })).toBeVisible({
      timeout: 35_000,
    });
  }
});

test("mobile dashboard stays within viewport and opens navigation", async ({ page }) => {
  test.skip(process.env.PLAYWRIGHT_LIVE_DEMO !== "1", "Requires the local benchmark API.");
  test.setTimeout(100_000);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Executive Overview" })).toBeVisible({
    timeout: 30000,
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Workspace sections" })).toBeVisible();
});

test("PCA selection, hypothetical scoring and constrained retention use the live API", async ({
  page,
}) => {
  test.skip(process.env.PLAYWRIGHT_LIVE_DEMO !== "1", "Requires the benchmark API");
  test.setTimeout(180_000);
  await page.goto("/dashboard/map");
  await expect(
    page.getByRole("img", { name: "Customer PCA projection showing PC1 and PC2" }),
  ).toBeVisible({ timeout: 40000 });
  await page.getByRole("combobox", { name: "Customer on map" }).selectOption({ index: 1 });
  await page.getByRole("link", { name: "Open Customer 360" }).click();
  await page.getByRole("link", { name: "Simulate changes" }).click();
  await page.getByRole("combobox", { name: "New contract" }).selectOption("Two year");
  await page.getByRole("button", { name: "Run simulation" }).click();
  await expect(page.getByText(/Propensity change/)).toBeVisible({ timeout: 35000 });
  await page.goto("/dashboard/retention");
  await page.getByRole("spinbutton", { name: "Budget (source units)" }).fill("24");
  await page.getByRole("spinbutton", { name: "Contact capacity" }).fill("1");
  await page.getByRole("button", { name: "Calculate plan" }).click();
  await expect(page.getByText("team utilization", { exact: true })).toBeVisible({ timeout: 35000 });
  await expect(page.getByText("Selected customers (1)", { exact: true })).toBeVisible();
});

test("reduced motion keeps a readable map alternative", async ({ page }) => {
  test.skip(process.env.PLAYWRIGHT_LIVE_DEMO !== "1", "Requires the benchmark API");
  test.setTimeout(100_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dashboard/map");
  await page.getByRole("button", { name: "3D view" }).click();
  await expect(page.getByText(/Reduced-motion preference is active/)).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
  await page.getByRole("button", { name: "Data table" }).click();
  await expect(page.getByRole("columnheader", { name: "PC3" })).toBeVisible();
});

test("Copilot guards workspace access and reports missing provider credentials", async ({
  page,
  request,
}) => {
  await page.goto("/dashboard/copilot");
  await expect(page.getByRole("heading", { name: "AI Analytics Copilot" })).toBeVisible();
  const origin = new URL(page.url()).origin;
  const unsafe = await request.post("/api/workspace-copilot/dashboard", {
    headers: { Origin: origin },
    data: { question: "SELECT * FROM customers" },
  });
  expect(unsafe.status()).toBe(422);
  const external = await request.post("/api/workspace-copilot/dashboard", {
    headers: { Origin: "https://external.example" },
    data: { question: "What is the risk distribution?" },
  });
  expect(external.status()).toBe(403);
  const privateRequest = await request.post("/api/workspace-copilot/workspace", {
    headers: { Origin: origin },
    data: { question: "What is the risk distribution?" },
    maxRedirects: 0,
  });
  expect(privateRequest.status()).toBe(307);
  expect(privateRequest.headers().location).toContain("/workspace-login");
  if (process.env.PLAYWRIGHT_NO_GROQ === "1") {
    await expect(page.getByText(/Live Copilot is unavailable/)).toBeVisible();
    await page
      .getByRole("button", { name: "Compare month-to-month and annual contracts." })
      .click();
    await expect(page.getByRole("textbox", { name: "Ask an analytics question" })).toHaveValue(
      "Compare month-to-month and annual contracts.",
    );
    await expect(page.getByRole("button", { name: "Ask", exact: true })).toBeDisabled();
    const unavailable = await request.post("/api/workspace-copilot/dashboard", {
      headers: { Origin: origin },
      data: { question: "What is the risk distribution?" },
    });
    expect(unavailable.status()).toBe(503);
    expect(await unavailable.json()).toHaveProperty(
      "error",
      expect.stringContaining("Groq credentials"),
    );
  }
});

test("CSV customer reference scores and exports a real benchmark prediction", async ({ page }) => {
  test.skip(process.env.PLAYWRIGHT_LIVE_DEMO !== "1", "Requires the local benchmark API.");
  test.setTimeout(100_000);
  const ref = "0008c275fa95c5fd59f7c2d7";
  await page.goto("/dashboard/predictions");
  await page.getByLabel("Customer-reference CSV").setInputFiles({
    name: "benchmark.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(`customer_ref\n${ref}\n`),
  });
  await page.getByRole("button", { name: "Score batch" }).click();
  await expect(page.getByRole("cell", { name: ref, exact: true })).toBeVisible({ timeout: 35000 });
  const downloadEvent = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export predictions CSV" }).click();
  const download = await downloadEvent;
  expect(download.suggestedFilename()).toBe("retainiq-predictions.csv");
  const stream = await download.createReadStream();
  let csv = "";
  for await (const chunk of stream) csv += chunk;
  expect(csv).toContain(ref);
  expect(csv).toContain('"4fd18808f1e672d0"');
});
