import { test, expect } from "@playwright/test";
import { randomBytes } from "node:crypto";

async function brand(page) {
  await expect(page.locator(".brandLogo svg").first()).toBeVisible();
  expect(
    await page
      .locator("img")
      .evaluateAll((images) =>
        images.every((img) => img.complete && img.naturalWidth > 0),
      ),
  ).toBe(true);
}
test("brand, policies, pricing and recovery", async ({ page }) => {
  for (const [path, title] of [
    ["/", "Local work"],
    ["/login", "Welcome back"],
    ["/terms", "Terms of Service"],
    ["/privacy", "Privacy Policy"],
    ["/sandbox-policy", "Sandbox & Escrow"],
    ["/pricing", "Transparent Pricing"],
    ["/non-existent-route", "404"],
  ]) {
    await page.goto(path);
    await expect(page.locator("h1").filter({ hasText: title })).toBeVisible();
    await brand(page);
  }
  await page.getByText("Go Home").click();
  await expect(page).toHaveURL("/");
});
test("pilot samples and printable agreements", async ({ page }) => {
  await page.goto("/jobs");
  await page.getByLabel("Search jobs").fill("Nursery gardener");
  await expect(page.getByText("Pilot sample", { exact: true })).toBeVisible();
  await page.goto("/login");
  await page.getByRole("button", { name: /Verified Worker/ }).click();
  await expect(page).toHaveURL("/worker/dashboard");
  await brand(page);
  await page.goto("/worker/jobs");
  await page.getByLabel("Search jobs").fill("Nursery gardener");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page
    .locator("article")
    .filter({ hasText: "Pilot sample" })
    .getByRole("button", { name: /View job/ })
    .click();
  await expect(page.getByRole("dialog")).toContainText(
    "curated pilot showcase",
  );
  await expect(
    page.getByRole("dialog").getByRole("button", { name: "Apply" }),
  ).toHaveCount(0);
  await page.goto("/worker/engagements");
  await page.getByText("Print / Save PDF").first().click();
  await expect(page.getByRole("dialog")).toContainText(
    "Sandbox / Non-Custodial Demo Receipt",
  );
  await page.emulateMedia({ media: "print" });
  await expect(page.locator(".printCopy")).toBeVisible();
  await expect(page.locator(".topbar")).toBeHidden();
  expect((await page.pdf()).length).toBeGreaterThan(5000);
});
test("change password and keep current session", async ({ page }) => {
  const password = "Az9" + randomBytes(10).toString("hex");
  await page.goto("/register");
  await page
    .locator("[type=email]")
    .fill(randomBytes(6).toString("hex") + "@example.org");
  await page.locator("[type=tel]").fill("9890123456");
  await page.locator("[type=password]").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL(/onboarding/);
  await page.goto("/settings/security");
  await page.getByLabel("Current password").fill(password);
  await page.getByLabel("New password").fill(password + "2");
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page.getByText(/Password changed/)).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Current password")).toBeVisible();
});
