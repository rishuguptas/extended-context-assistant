import { defineConfig, devices } from '@playwright/test';

/**
 * Playwright Configuration for BMAD Frontend E2E Tests
 * Test Architect: Murat (TEA)
 * 
 * See https://playwright.dev/docs/test-configuration
 */
export default defineConfig({
    testDir: './tests/e2e',

    /* Run tests in files in parallel */
    fullyParallel: true,

    /* Fail the build on CI if you accidentally left test.only in the source code */
    forbidOnly: !!process.env.CI,

    /* Retry on CI only */
    retries: process.env.CI ? 2 : 0,

    /* Opt out of parallel tests on CI */
    workers: process.env.CI ? 1 : undefined,

    /* Reporter to use */
    reporter: [
        ['html', { outputFolder: 'test-results/html' }],
        ['junit', { outputFile: 'test-results/junit.xml' }],
        ['list']
    ],

    /* Timeouts */
    timeout: 60 * 1000, // Test timeout: 60s
    expect: {
        timeout: 15 * 1000, // Assertion timeout: 15s
    },

    /* Shared settings for all the projects below */
    use: {
        /* Base URL for navigation */
        baseURL: process.env.BASE_URL || 'http://localhost:8002',

        /* Collect trace only on failure */
        trace: 'retain-on-failure',

        /* Screenshot only on failure */
        screenshot: 'only-on-failure',

        /* Video only on failure */
        video: 'retain-on-failure',

        /* Action timeout */
        actionTimeout: 15 * 1000, // 15s

        /* Navigation timeout */
        navigationTimeout: 30 * 1000, // 30s
    },

    /* Configure projects for major browsers */
    projects: [
        {
            name: 'chromium',
            use: { ...devices['Desktop Chrome'] },
        },

        {
            name: 'firefox',
            use: { ...devices['Desktop Firefox'] },
        },

        {
            name: 'webkit',
            use: { ...devices['Desktop Safari'] },
        },

        /* Test against mobile viewports (optional) */
        // {
        //   name: 'Mobile Chrome',
        //   use: { ...devices['Pixel 5'] },
        // },
        // {
        //   name: 'Mobile Safari',
        //   use: { ...devices['iPhone 12'] },
        // },
    ],

    /* Run your local dev server before starting the tests */
    webServer: {
        command: 'python3.9 -m uvicorn server:app --host 0.0.0.0 --port 8002',
        url: 'http://localhost:8002',
        reuseExistingServer: !process.env.CI,
        timeout: 120 * 1000, // 2 minutes for server startup
    },
});
