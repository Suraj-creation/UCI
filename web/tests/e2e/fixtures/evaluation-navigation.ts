import { expect, type Page } from '@playwright/test'

export async function openEvaluationTool(page: Page, name: string) {
  const tools = page.getByRole('link', { name: 'Work tools', exact: true })
  await expect(tools).toBeVisible({ timeout: 30_000 })
  if ((await tools.getAttribute('aria-current')) !== 'page') await tools.click()
  const summary = page.locator('summary').filter({ has: page.getByText(name, { exact: true }) })
  await expect(summary).toBeVisible({ timeout: 30_000 })
  const disclosure = summary.locator('..')
  if (!(await disclosure.evaluate(node => (node as HTMLDetailsElement).open))) await summary.click()
  await expect(disclosure).toHaveJSProperty('open', true)
}
