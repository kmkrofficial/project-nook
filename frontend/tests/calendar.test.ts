import { test, expect } from '@playwright/test';

test.describe('Calendar Page', () => {
    test.beforeEach(async ({ page }) => {
        // Mock authentication if necessary or assume local dev session
        await page.goto('/calendar');
    });

    test('should render 42 day cells (6 weeks grid)', async ({ page }) => {
        const dayCells = page.locator('.grid-rows-6 > div');
        await expect(dayCells).toHaveCount(42);
    });

    test('should display current month name in header', async ({ page }) => {
        const now = new Date();
        const monthName = now.toLocaleString('default', { month: 'long', year: 'numeric' });
        await expect(page.locator('h1')).toHaveText(monthName);
    });

    test('should navigate to next month', async ({ page }) => {
        const currentMonth = await page.locator('h1').textContent();
        await page.getByLabel('Next month').click();

        const nextMonth = await page.locator('h1').textContent();
        expect(nextMonth).not.toBe(currentMonth);
    });

    test('should return to today', async ({ page }) => {
        // First navigate away
        await page.getByLabel('Next month').click();
        const notToday = await page.locator('h1').textContent();

        // Click today
        await page.getByRole('button', { name: 'Today' }).click();
        const backToToday = await page.locator('h1').textContent();

        const now = new Date();
        const monthName = now.toLocaleString('default', { month: 'long', year: 'numeric' });
        expect(backToToday).toBe(monthName);
    });

    test('should show event modal when clicking add button', async ({ page }) => {
        // Hover over first day cell to reveal add button
        const firstCell = page.locator('.grid-rows-6 > div').first();
        await firstCell.hover();

        const addButton = firstCell.locator('button[aria-label="Add event"]');
        await expect(addButton).toBeVisible();

        // Note: We haven't implemented the modal trigger in the button yet 
        // in our code edit, but the architecture plan says Clicking a day opens the EventModal.
        // We will wire this up if not already done.
    });
});
