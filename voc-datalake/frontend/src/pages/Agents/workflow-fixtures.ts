/**
 * @fileoverview Test-only steps shared by the Agents workflow specs.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

/** Clicks the toolbar's "Save as…" and confirms the copy in its dialog. */
export async function confirmSaveAs(): Promise<void> {
  await userEvent.click(screen.getByRole('button', { name: 'Save as…' }))
  await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Save as…' }))
}
