/**
 * @fileoverview A retention window set on a source's card as an administrator would (the Sources page and the
 * retention windows editor): "Keep reviews forever" unticked, so the default days apply, and a legal basis.
 */
import { screen, within } from '@testing-library/react'
import type userEvent from '@testing-library/user-event'

type User = ReturnType<typeof userEvent.setup>

/** Sets a window on the card `region` with the basis "Partner contract" (nothing saved yet). */
export async function setPartnerWindow(user: User, region: HTMLElement): Promise<void> {
  await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
  await user.type(within(region).getByLabelText('Legal basis'), 'Partner contract')
}

/** {@link setPartnerWindow}, then Save. */
export async function setPartnerWindowAndSave(user: User, region: HTMLElement): Promise<void> {
  await setPartnerWindow(user, region)
  await user.click(screen.getByRole('button', { name: 'Save' }))
}
