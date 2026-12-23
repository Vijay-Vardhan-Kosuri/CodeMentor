import { test, expect } from "@playwright/test";

test.describe("Authentication E2E", () => {
  test("login page renders and navigates to register", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByText("CodeMentor AI")).toBeVisible();
    await page.getByRole("link", { name: /create an account/i }).click();
    await expect(page).toHaveURL(/\/register/);
    await expect(page.getByText("Create Account")).toBeVisible();
  });
});
