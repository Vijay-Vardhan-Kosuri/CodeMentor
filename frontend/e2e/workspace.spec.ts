import { test, expect } from "@playwright/test";

test.describe("Protected Workspace E2E", () => {
  test("unauthenticated visitor is redirected to login", async ({ page }) => {
    await page.goto("/projects");
    await expect(page).toHaveURL(/\/login/);
  });
});
