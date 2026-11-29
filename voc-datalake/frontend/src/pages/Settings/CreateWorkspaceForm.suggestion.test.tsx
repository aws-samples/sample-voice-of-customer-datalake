/**
 * Create a workspace suggests an address from the name (workspacePath.ts `suggestWorkspaceSlug`) while the slug field
 * is empty: "Suggested: <slug>" with a "Use it" button (named by its visible words, described by the suggestion) that
 * fills the field and focuses it, the suggestion named in the field's description; a typed or pasted slug is never
 * replaced, and a name with no valid slug suggests none. One case per test.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../../test/query-client'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi, resetFetchApi } from '@test/fetchApiRoutes'
import CreateWorkspaceForm from './CreateWorkspaceForm'

const CAFE = 'Café Field Ops'
const CAFE_SLUG = 'cafe-field-ops'

function renderForm(): void {
  render(<QueryClientProvider client={createTestQueryClient()}><CreateWorkspaceForm onCreated={vi.fn()} /></QueryClientProvider>)
}

const slugField = () => screen.getByLabelText('Address (slug)')
const nameField = () => screen.getByLabelText('Name')
const useIt = () => screen.queryByRole('button', { name: 'Use it' })

beforeEach(() => { resetFetchApi() })

describe('the suggested address in Create a workspace', () => {
  it('is shown from the name while the slug field is empty', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    expect(screen.getByText(CAFE_SLUG).closest('span')).toHaveTextContent(`Suggested: ${CAFE_SLUG}`)
  })

  it('has a Use it button named by its visible words and described by the suggestion', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    expect(useIt()).toHaveAccessibleDescription(`Suggested: ${CAFE_SLUG}`)
  })

  it('fills the slug field when Use it is pressed', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    await userEvent.click(screen.getByRole('button', { name: 'Use it' }))
    expect(slugField()).toHaveValue(CAFE_SLUG)
  })

  it('focuses the slug field when Use it is pressed', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    await userEvent.click(screen.getByRole('button', { name: 'Use it' }))
    expect(slugField()).toHaveFocus()
  })

  it('fills the slug field with Enter on Use it, sending nothing', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    screen.getByRole('button', { name: 'Use it' }).focus()
    await userEvent.keyboard('{Enter}')
    expect(slugField()).toHaveValue(CAFE_SLUG)
    // Any call, with or without a scope argument: a POST to the create route would be one.
    expect(fetchApi.mock.calls.filter(([path, init]) => path === '/platform/workspaces' && init?.method === 'POST')).toStrictEqual([])
  })

  it('never replaces a slug typed first', async () => {
    renderForm()
    await userEvent.type(slugField(), 'trail-ops')
    await userEvent.type(nameField(), CAFE)
    expect(useIt()).toBeNull()
    expect(slugField()).toHaveValue('trail-ops')
  })

  it('is not shown for a pasted slug', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    await userEvent.click(slugField())
    await userEvent.paste('trail-ops')
    expect(useIt()).toBeNull()
    expect(slugField()).toHaveValue('trail-ops')
  })

  it('comes back when a typed slug is cleared, without filling the field', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    await userEvent.type(slugField(), 'trail-ops')
    await userEvent.clear(slugField())
    expect(useIt()).not.toBeNull()
    expect(slugField()).toHaveValue('')
  })

  it('is not shown for a name whose only slug is reserved', async () => {
    renderForm()
    await userEvent.type(nameField(), 'Admin')
    expect(useIt()).toBeNull()
  })

  it('is part of the slug field\'s description while shown', async () => {
    renderForm()
    await userEvent.type(nameField(), CAFE)
    expect(slugField()).toHaveAccessibleDescription(expect.stringContaining(`Suggested: ${CAFE_SLUG}`))
  })
})
