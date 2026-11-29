/**
 * @fileoverview Steps the Sources editor's specs share: the body of the last `PUT /settings/sources`, the save that
 * keeps Support tickets' reviews forever, and the edit that adds a `webscraper` profile before it.
 */
import { screen, within } from '@testing-library/react'
import type { UserEvent } from '@testing-library/user-event'
import { fetchApi } from './fetchApiRoutes'
import { parsedJson } from './jsonText'

/** The body of the last `PUT /settings/sources`. */
export function savedSourcesBody(): unknown {
  const call = fetchApi.mock.calls.filter(([endpoint, options]) => endpoint === '/settings/sources' && options?.method === 'PUT').at(-1)
  return parsedJson(call?.[1]?.body)
}

/** Ticks Support tickets' "Keep reviews forever" (the fixture's retention period has no legal basis, which blocks a
 *  save) and clicks Save. */
export async function keepSupportForeverAndSave(user: UserEvent): Promise<void> {
  const support = screen.getByRole('region', { name: 'Support tickets' })
  await user.click(within(support).getByRole('checkbox', { name: 'Keep reviews forever' }))
  await user.click(screen.getByRole('button', { name: 'Save' }))
}

/** Adds a `webscraper` profile, then {@link keepSupportForeverAndSave}. */
export async function addWebscraperKeepSupportAndSave(user: UserEvent): Promise<void> {
  await user.type(await screen.findByLabelText('Add a source profile'), 'webscraper{Enter}')
  await keepSupportForeverAndSave(user)
}
