import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

test.use({
  video: {
    mode: 'on',
    size: { width: 1280, height: 720 },
  },
})

test('录屏：告警列表 → 研判 → 详情', async ({ page }) => {
  test.setTimeout(180_000)
  await page.setViewportSize({ width: 1280, height: 720 })

  await page.goto('/')
  await expect(page.getByRole('heading', { name: '告警列表' })).toBeVisible()
  await page.waitForTimeout(800)

  await page.getByTestId('judge-ALM-20260301-0001').click()
  await expect(page.getByText('告警研判运行')).toBeVisible()
  await page.waitForTimeout(600)

  await page.getByTestId('submit-run').click()
  await expect(page.getByTestId('detail-title')).toBeVisible({ timeout: 120_000 })
  await expect(page.getByTestId('tool-trace')).toBeVisible()
  await expect(page.getByTestId('tokens')).toBeVisible()
  await expect(page.getByTestId('final-text')).toBeVisible()
  await page.waitForTimeout(1500)

  // scroll to show trace
  await page.getByTestId('tool-trace').scrollIntoViewIfNeeded()
  await page.waitForTimeout(1000)
  await page.getByTestId('guard-log').scrollIntoViewIfNeeded()
  await page.waitForTimeout(800)
})
