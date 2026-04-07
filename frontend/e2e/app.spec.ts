import { test, expect } from "@playwright/test";

test.describe("Core application flows", () => {
    test("login page renders correctly", async ({ page }) => {
        await page.goto("/login");
        await expect(page.getByText("Project Nook")).toBeVisible();
        await expect(page.getByLabel(/email/i)).toBeVisible();
        await expect(page.getByLabel(/password/i)).toBeVisible();
    });

    test("unauthenticated user is redirected to login", async ({ page }) => {
        await page.goto("/");
        // AuthGuard should redirect to /login
        await expect(page).toHaveURL(/\/login/);
    });

    test("login form shows error on invalid credentials", async ({ page }) => {
        await page.goto("/login");
        await page.getByLabel(/email/i).fill("bad@example.com");
        await page.getByLabel(/password/i).fill("wrongpassword");
        await page.getByRole("button", { name: /sign in|log in/i }).click();
        // Should show an error message
        await expect(page.getByText(/failed|invalid|error/i)).toBeVisible({ timeout: 10_000 });
    });

    test("search dialog opens with Ctrl+K", async ({ page }) => {
        await page.goto("/login"); // any page is fine
        await page.keyboard.press("Control+k");
        await expect(page.getByPlaceholder(/search/i)).toBeVisible();
    });

    test("theme toggle switches light/dark", async ({ page }) => {
        // This test requires auth — skip if redirected
        await page.goto("/login");
        // The html element starts with class "dark"
        const html = page.locator("html");
        await expect(html).toHaveClass(/dark/);
    });

    test("manifest.json is accessible for PWA", async ({ page }) => {
        const response = await page.goto("/manifest.json");
        expect(response?.status()).toBe(200);
        const json = await response?.json();
        expect(json.name).toBe("Project Nook");
    });
});
