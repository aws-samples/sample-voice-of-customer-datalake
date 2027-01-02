/**
 * @fileoverview The unsaved-changes dialog a guarded action opens (components/UnsavedChangesGuard/UnsavedChangesDialog.tsx), as specs answer it:
 * found by its title, one of its buttons pressed.
 */
import { screen, within } from '@testing-library/react'
import enComponents from '../../public/locales/en/components.json'

/** A button of the dialog, by what it does. */
type UnsavedChoice = 'save' | 'discard' | 'cancel'

/** The open dialog's button for `choice` (waits for the dialog). */
export async function unsavedChangesButton(choice: UnsavedChoice): Promise<HTMLElement> {
  const dialog = await screen.findByRole('dialog', { name: enComponents.unsavedChanges.title })
  return within(dialog).getByRole('button', { name: enComponents.unsavedChanges[choice] })
}
