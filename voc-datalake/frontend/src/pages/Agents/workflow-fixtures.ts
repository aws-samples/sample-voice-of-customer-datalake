/**
 * @fileoverview Test-only steps shared by the Agents workflow specs.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { chooseEditorAction } from '@test/workflowEditorMenu'

/** Chooses "Save as…" in the toolbar's More menu and confirms the copy in its dialog. */
export async function confirmSaveAs(): Promise<void> {
  await chooseEditorAction('Save as…')
  await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Save as…' }))
}
