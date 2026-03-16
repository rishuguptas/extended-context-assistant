import { test, expect } from '@playwright/test';

/**
 * E2E Tests: Chat Interface
 * Test Architect: Murat (TEA)
 * 
 * Tests the chat interface functionality including:
 * - Sending messages
 * - Receiving responses
 * - Message history display
 */

test.describe('Chat Interface', () => {
    test.beforeEach(async ({ page }) => {
        // Navigate to the app
        await page.goto('/');

        // Wait for page to load
        await expect(page.locator('h1')).toBeVisible();
    });

    test('should load homepage with chat interface', async ({ page }) => {
        // Verify key UI elements are present
        await expect(page.locator('[data-testid="chat-input"]')).toBeVisible();
        await expect(page.locator('[data-testid="send-button"]')).toBeVisible();
        await expect(page.locator('[data-testid="chat-history"]')).toBeVisible();
    });

    test('should send message and receive response', async ({ page }) => {
        const testMessage = 'What is 2+2?';

        // Type message
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill(testMessage);

        // Send message
        await page.locator('[data-testid="send-button"]').click();

        // Verify message appears in chat history
        await expect(page.locator(`text=${testMessage}`)).toBeVisible();

        // Wait for response (up to 30s for LLM)
        await expect(page.locator('[data-testid="chat-history"] .assistant-message'))
            .toBeVisible({ timeout: 30000 });

        // Verify response is not empty
        const responseText = await page.locator('[data-testid="chat-history"] .assistant-message').last().textContent();
        expect(responseText).toBeTruthy();
        expect(responseText!.length).toBeGreaterThan(0);
    });

    test('should display thinking indicator while processing', async ({ page }) => {
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill('Test message');

        // Click send
        await page.locator('[data-testid="send-button"]').click();

        // Thinking indicator should appear
        await expect(page.locator('[data-testid="thinking-indicator"]'))
            .toBeVisible({ timeout: 5000 });
    });

    test('should store budget rule from conversation', async ({ page }) => {
        // Send budget constraint
        const chatInput = page.locator('[data-testid="chat-input"]');
        await chatInput.fill('My budget is $5000');
        await page.locator('[data-testid="send-button"]').click();

        // Wait for response
        await page.waitForTimeout(2000);

        // Check rule plane for budget rule
        await page.locator('[data-testid="rule-plane"]').click();

        // Verify budget rule appears
        await expect(page.locator('text=/budget.*5000/i')).toBeVisible({ timeout: 10000 });
    });
});
