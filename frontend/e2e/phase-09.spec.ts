import { expect, test } from "@playwright/test";

test("homepage is reachable from the workspace and sign-in screen", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dashboard/reports");
  await page.getByRole("link", { name: "RetainIQ home" }).click();
  await expect(page).toHaveURL("/");

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/dashboard/reports");
  await page.getByRole("link", { name: "Back to homepage" }).click();
  await expect(page).toHaveURL("/");

  await page.goto("/workspace-login");
  await page.getByRole("link", { name: "Back to homepage" }).click();
  await expect(page).toHaveURL("/");
});

test("workspace picker requires an authenticated account", async ({ page }) => {
  await page.goto("/workspace-select");
  await expect(page).toHaveURL(/\/workspace-login$/);
  await expect(page.getByRole("heading", { name: "Workspace sign in" })).toBeVisible();
});

test("the benchmark renders monitoring provenance and a scoped distribution", async ({ page }) => {
  test.skip(
    process.env.PLAYWRIGHT_LIVE_DEMO !== "1",
    "Requires the benchmark API and pinned artifacts.",
  );
  test.setTimeout(90_000);
  await page.goto("/dashboard/models");
  await expect(page.getByRole("heading", { name: "Model monitoring" })).toBeVisible({
    timeout: 35000,
  });
  await expect(page.getByText(/The demo sample overlaps the training reference/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Prediction distribution" })).toBeVisible();
  await expect(page.getByText(/Live performance is unavailable/)).toBeVisible();
});
