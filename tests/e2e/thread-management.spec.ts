import { test, expect } from '@playwright/test';

/**
 * E2E Tests: Thread Management
 * Test Architect: Murat (TEA)
 * 
 * Tests thread creation, switching, and persistence.
 */

test.describe('Thread Management', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto('/');
        // Handle prompts automatically
        page.on('dialog', async dialog => {
            if (dialog.type() === 'prompt') {
                await dialog.accept(dialog.defaultValue() || 'New Thread');
            } else if (dialog.type() === 'confirm') {
                await dialog.accept();
            } else {
                await dialog.dismiss();
            }
        });
    });

    test('should create new thread', async ({ page }) => {
        // Click new thread button
        await page.locator('[data-testid="new-thread-button"]').click();

        // Verify new thread UI appears
        await expect(page.locator('[data-testid="thread-sidebar"]')).toContainText('New Thread');
    });

    test('should switch between threads', async ({ page }) => {
        // Create first thread and send message
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill('Thread 1 message');
        await page.locator('[data-testid="send-button"]').click();
        await page.waitForTimeout(1000);

        // Create second thread
        await page.locator('[data-testid="new-thread-button"]').click();
        await page.waitForTimeout(500);

        // Send different message in thread 2
        await chatInput.fill('Thread 2 message');
        await page.locator('[data-testid="send-button"]').click();
        await page.waitForTimeout(1000);

        // Switch back to thread 1
        // Note: thread-list contains li elements, we need to click the first one
        await page.locator('[data-testid="thread-list"] [data-testid^="thread-item-"]').first().click();

        // Verify thread 1 message is visible
        await expect(page.locator('text=Thread 1 message')).toBeVisible();
        await expect(page.locator('text=Thread 2 message')).not.toBeVisible();
    });

    test('should persist threads after page refresh', async ({ page }) => {
        // Send a message to create thread
        const uniqueMessage = `Test message ${Date.now()}`;
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill(uniqueMessage);
        await page.locator('[data-testid="send-button"]').click();
        await page.waitForTimeout(2000);

        // Refresh page
        await page.reload();

        // Verify thread still exists in sidebar
        await expect(page.locator('[data-testid="thread-sidebar"]')).toBeVisible();

        // Click on thread to load it
        await page.locator('[data-testid="thread-list"] [data-testid^="thread-item-"]').first().click();

        // Verify message is still there
        await expect(page.locator(`text=${uniqueMessage}`)).toBeVisible();
    });

    test('should isolate rules between threads', async ({ page }) => {
        // Thread 1: Set budget $5000
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill('My budget is $5000');
        await page.locator('[data-testid="send-button"]').click();
        await page.waitForTimeout(2000);

        // Create thread 2
        await page.locator('[data-testid="new-thread-button"]').click();
        await page.waitForTimeout(500);

        // Thread 2: Set budget $10000
        await chatInput.fill('My budget is $10000');
        await page.locator('[data-testid="send-button"]').click();
        await page.waitForTimeout(2000);

        // Check thread 2 rule plane
        await page.locator('[data-testid="rule-plane"]').click();
        await expect(page.locator('text=/10000/i')).toBeVisible();

        // Switch to thread 1
        await page.locator('[data-testid="thread-list"] [data-testid^="thread-item-"]').first().click();
        await page.waitForTimeout(500);

        // Verify thread 1 still has $5000, not $10000
        await page.locator('[data-testid="rule-plane"]').click();
        await expect(page.locator('text=/5000/i')).toBeVisible();
        await expect(page.locator('text=/10000/i')).not.toBeVisible();
    });
});
