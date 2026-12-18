import { expect, test } from '@playwright/test'

test('landing page leads into the demo', async ({ page }) => {
  await page.goto('/')
  const cta = page.getByRole('link', { name: 'Open the live demo' })
  await expect(cta).toBeVisible()
  await cta.click()
  await expect(page).toHaveURL(/\/app\/today$/)
  await expect(page.getByRole('heading', { name: /Your day/ })).toBeVisible()
})

test('landing page fits a phone with the CTA in the first screen', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'Open the live demo' })).toBeInViewport()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
})

test('portfolio shows the book', async ({ page }) => {
  await page.goto('/app/portfolio')
  await expect(page.getByText('$1.53M')).toBeVisible()
})

test('an account deep link loads directly', async ({ page }) => {
  await page.goto('/app/accounts/riverbend-health')
  await expect(page.getByRole('heading', { name: 'Riverbend Health' })).toBeVisible()
  await expect(page.getByText('92 of 100 points.')).toBeVisible()
})

test('Copilot streams a cited answer with the Fake engine', async ({ page }) => {
  await page.goto('/app/copilot')
  await page.getByRole('combobox', { name: 'Engine' }).click()
  await page.getByRole('option', { name: /Fake engine/ }).click()
  await page.getByLabel(/API key/).fill('test')
  await page.getByRole('button', { name: 'Use key' }).click()
  await page.getByLabel('Ask Copilot').fill('Which accounts are at risk?')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('5 accounts at risk')).toBeVisible()
  await page.getByText(/Used 1 data tool/).click()
  await expect(page.getByText('get_portfolio_risk')).toBeVisible()
  await page.getByRole('button', { name: 'Source T-5101' }).click()
  await expect(page.getByText('EHR scheduling feed drops encounters')).toBeVisible()
})
