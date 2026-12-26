/**
 * @fileoverview The workflow editor's toolbar in tests: Save is a button, and every other action (Save as, Import,
 * Reset to template, Clear canvas, Export, History) is an item of its one More menu (docs/kiro-design-system.md
 * rule 10).
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

/** The More menu button's name. */
export const EDITOR_MORE = 'More workflow actions'

/** The More menu's button, once the workflow has loaded (the editor's toolbar is there). */
export function findEditorMore(): Promise<HTMLElement> {
  return screen.findByRole('button', { name: EDITOR_MORE })
}

/** Open the More menu and choose `name`. */
export async function chooseEditorAction(name: string): Promise<void> {
  await userEvent.click(screen.getByRole('button', { name: EDITOR_MORE }))
  await userEvent.click(screen.getByRole('menuitem', { name }))
}

/** The More menu's items, in order (opened, read, closed with Escape). */
export async function editorActionNames(): Promise<string[]> {
  await userEvent.click(screen.getByRole('button', { name: EDITOR_MORE }))
  const names = screen.getAllByRole('menuitem').map((item) => item.textContent ?? '')
  await userEvent.keyboard('{Escape}')
  return names
}
