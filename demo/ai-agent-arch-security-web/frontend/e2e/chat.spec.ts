import { expect, test } from '@playwright/test'

test('agent chat multi-turn shows reply and tool-trace', async ({ page }) => {
  test.setTimeout(180_000)
  await page.goto('/chat')
  await expect(page.getByRole('heading', { name: 'Agent 对话' })).toBeVisible()
  await page.getByTestId('chat-new').click()
  const input = page.getByTestId('chat-input')
  await input.click()
  await input.fill('请研判 ALM-20260301-0001')
  await expect(input).toHaveValue('请研判 ALM-20260301-0001')
  await page.getByTestId('chat-send').click()
  await expect(page.getByTestId('chat-messages')).toContainText('你', {
    timeout: 10_000,
  })
  await expect(page.getByTestId('chat-messages')).toContainText('助手', {
    timeout: 120_000,
  })
  await expect(page.getByTestId('chat-tool-trace')).toBeVisible({ timeout: 30_000 })
})
