import { expect, test } from '@playwright/test'

test('alarms list then judge run shows trace and tokens', async ({ page }) => {
  test.setTimeout(180_000)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: '告警列表' })).toBeVisible()
  await page.getByTestId('judge-ALM-20260301-0001').click()
  await expect(page.getByText('告警研判运行')).toBeVisible()
  await page.getByTestId('submit-run').click()
  await expect(page.getByTestId('detail-title')).toBeVisible({ timeout: 120_000 })
  await expect(page.getByTestId('tool-trace')).toBeVisible()
  await expect(page.getByTestId('tokens')).toBeVisible()
  await expect(page.getByTestId('final-text')).toBeVisible()
})
