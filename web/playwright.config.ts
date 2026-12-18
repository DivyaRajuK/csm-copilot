import { defineConfig, devices } from '@playwright/test'

// End-to-end smoke test against a running container (CI: deploy/docker-compose.yml + docker-compose.ci.yml).
// Locally it uses the installed Google Chrome; CI installs Playwright's Chromium.
export default defineConfig({
  testDir: 'e2e',
  timeout: 30_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://127.0.0.1:8094',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], ...(process.env.CI ? {} : { channel: 'chrome' }) } }],
})
