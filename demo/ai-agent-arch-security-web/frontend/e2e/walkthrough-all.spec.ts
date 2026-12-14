import { expect, test } from '@playwright/test'

test.use({
  video: {
    mode: 'on',
    size: { width: 1280, height: 720 },
  },
})

test('录屏：告警 → 研判 → Agent对话 → 章节', async ({ page }) => {
  test.setTimeout(600_000)
  await page.setViewportSize({ width: 1280, height: 720 })

  // 1) 告警列表
  await page.goto('/')
  await expect(page.getByRole('heading', { name: '告警列表' })).toBeVisible()
  await page.waitForTimeout(900)

  // 2) 研判 → 详情
  await page.getByTestId('judge-ALM-20260301-0001').click()
  await expect(page.getByText('告警研判运行')).toBeVisible()
  await page.waitForTimeout(700)
  await page.getByTestId('submit-run').click()
  await expect(page.getByTestId('detail-title')).toBeVisible({ timeout: 120_000 })
  await expect(page.getByTestId('tool-trace')).toBeVisible()
  await expect(page.getByTestId('tokens')).toBeVisible()
  await expect(page.getByTestId('final-text')).toBeVisible()
  await page.waitForTimeout(1000)
  await page.getByTestId('tool-trace').scrollIntoViewIfNeeded()
  await page.waitForTimeout(900)
  await page.getByTestId('guard-log').scrollIntoViewIfNeeded()
  await page.waitForTimeout(800)

  // 3) Agent 对话
  await page.getByRole('link', { name: 'Agent 对话' }).click()
  await expect(page.getByRole('heading', { name: 'Agent 对话' })).toBeVisible()
  await page.waitForTimeout(600)
  await page.getByTestId('chat-new').click()
  await page.waitForTimeout(500)
  const input = page.getByTestId('chat-input')
  await input.click()
  await input.fill('请研判 ALM-20260301-0001')
  await expect(input).toHaveValue('请研判 ALM-20260301-0001')
  await page.getByTestId('chat-send').click()
  await expect(page.getByTestId('chat-messages')).toContainText('助手', {
    timeout: 120_000,
  })
  await expect(page.getByTestId('chat-tool-trace')).toBeVisible({ timeout: 30_000 })
  await page.getByTestId('chat-tool-trace').scrollIntoViewIfNeeded()
  await page.waitForTimeout(1200)

  // 4) 章节 API：s02（无 LLM）+ s03（Agent 循环）
  await page.getByRole('link', { name: '章节 API' }).click()
  await expect(page.getByText('章节 API 入口')).toBeVisible()
  await page.waitForTimeout(700)
  await page.getByTestId('section-s02').click()
  await expect(page.getByTestId('section-out')).toContainText('"section": "s02"', {
    timeout: 30_000,
  })
  await page.waitForTimeout(900)
  await page.getByTestId('section-s03').click()
  await expect(page.getByTestId('section-out')).toContainText('"section": "s03"', {
    timeout: 180_000,
  })
  await page.getByTestId('section-out').scrollIntoViewIfNeeded()
  await page.waitForTimeout(1500)
})
