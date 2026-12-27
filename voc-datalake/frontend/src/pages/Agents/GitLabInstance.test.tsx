/**
 * @fileoverview A self-managed GitLab instance on Agents → Connections (8.00.00, G256): the GitLab dialog's instance
 * field (empty for gitlab.com), the address sent as the server stores it, an address off the rule said before anything
 * is sent, the field read only once the connection is stored (the instance never changes, so an edit never sends it),
 * and the instance in the row's details. The rule itself is connectionRules.test.ts's.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { said } from '@test/describedField'
import { chooseInRowMenu, openAddConnection, saveConnection } from '@test/connectionDialog'
import type { RouteHandler } from '@test/fetchApiRoutes'

// A fake token: the shape GitLab's tokens have, nothing more.
const TOKEN = `glpat-${'y'.repeat(24)}`
const LIST = 'GET /agents/engineering/connections'
const PUT = 'PUT /agents/engineering/connections/docs'
const REPOSITORY = 'example-group/web/docs'
const INSTANCE = 'gitlab.example.com'
const FIELD = 'GitLab instance'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
const { EngineeringConnections } = await import('./EngineeringConnections')

const stored = (fields: Record<string, unknown> = {}) => ({
  connection_id: 'docs', host: 'gitlab', gitlab_host: INSTANCE, repository: REPOSITORY, default_branch: 'main',
  version: 2, credential: { kind: 'project_token', set: true, app_id: null, installation_id: null, expires_at: '2027-11-01',
    expires_in_days: 300 },
  created_at: '2026-11-01T10:00:00Z', created_by: 'admin-a', updated_at: '2026-11-02T10:00:00Z', updated_by: 'admin-b',
  ...fields,
})

function renderConnections(listed: readonly unknown[], put?: RouteHandler) {
  routeFetchApi({
    [LIST]: () => ({ connections: listed, limit: 20 }), 'GET /agents/engineering/github-apps': () => ({ apps: [], limit: 5 }),
    ...(put === undefined ? {} : { [PUT]: put }),
  }, { missStatus: 500 })
  renderWithQueryClient(<TestRouter><EngineeringConnections /></TestRouter>, createTestQueryClient())
}

/** The add dialog over an empty list, on GitLab, its id, project and token typed: the dialog. */
async function addGitlab(put: RouteHandler) {
  renderConnections([], put)
  const dialog = await openAddConnection('gitlab')
  await userEvent.type(within(dialog).getByLabelText('Connection id'), 'docs')
  await userEvent.type(within(dialog).getByLabelText('Project path'), REPOSITORY)
  within(dialog).getByLabelText('Project access token').focus()
  await userEvent.paste(TOKEN)
  return dialog
}

beforeEach(() => { resetFetchApi() })

describe('a new GitLab connection\'s instance', () => {
  it('is empty for gitlab.com, says what it takes, and is not sent when left empty', async () => {
    const put = vi.fn((_body: unknown) => ({ connection: stored({ gitlab_host: 'gitlab.com' }), created: true }))
    const dialog = await addGitlab(put)
    expect(within(dialog).getByLabelText(FIELD)).toHaveValue('')
    expect(said(dialog, FIELD)).toStrictEqual(['false', expect.stringContaining('Leave empty for gitlab.com')])
    await saveConnection(dialog)
    expect(await screen.findByText(`${REPOSITORY} is added.`)).toBeInTheDocument()
    expect(put.mock.calls).toStrictEqual([[{ host: 'gitlab', repository: REPOSITORY, default_branch: 'main',
      credential: { token: TOKEN } }]])
  })

  it('sends a self-managed instance as the server stores it', async () => {
    const put = vi.fn((_body: unknown) => ({ connection: stored(), created: true }))
    const dialog = await addGitlab(put)
    await userEvent.type(within(dialog).getByLabelText(FIELD), 'https://GitLab.Example.com/')
    await saveConnection(dialog)
    expect(await screen.findByText(`${REPOSITORY} is added.`)).toBeInTheDocument()
    expect(put.mock.calls).toStrictEqual([[{ host: 'gitlab', repository: REPOSITORY, default_branch: 'main',
      gitlab_host: INSTANCE, credential: { token: TOKEN } }]])
  })

  it.each(['198.51.100.5', 'http://gitlab.example.com', 'https://gitlab.example.com/group', 'gitlab.internal',
    'ops@gitlab.example.com', 'gitlab.example.com:8443'])('says what is wrong with %s before anything is sent', async (typed) => {
    const put = vi.fn()
    const dialog = await addGitlab(put)
    await userEvent.type(within(dialog).getByLabelText(FIELD), typed)
    await saveConnection(dialog)
    expect([said(dialog, FIELD), put.mock.calls]).toStrictEqual([
      ['true', 'Enter the instance’s public address, as in https://gitlab.example.com: https on port 443, no path, no IP address or private name.'],
      [],
    ])
  })

  it('is no field of a GitHub connection', async () => {
    renderConnections([])
    const dialog = await openAddConnection()
    expect(within(dialog).queryByLabelText(FIELD)).not.toBeInTheDocument()
  })
})

describe('a stored GitLab connection\'s instance', () => {
  it('is shown read only, says it never changes, and an edit never sends it', async () => {
    const put = vi.fn((_body: unknown) => ({ connection: stored({ default_branch: 'trunk' }), created: false }))
    renderConnections([stored()], put)
    await chooseInRowMenu(`Actions for ${REPOSITORY}`, 'Edit connection…')
    const dialog = screen.getByRole('dialog', { name: `Edit the connection to ${REPOSITORY}` })
    const field = within(dialog).getByLabelText(FIELD)
    expect([field, said(dialog, FIELD)[1]]).toStrictEqual([
      expect.objectContaining({ value: INSTANCE, readOnly: true }), expect.stringContaining('never changes'),
    ])
    const branch = within(dialog).getByLabelText('Default branch')
    await userEvent.clear(branch)
    await userEvent.type(branch, 'trunk')
    await saveConnection(dialog)
    expect(await screen.findByText(`${REPOSITORY} is saved.`)).toBeInTheDocument()
    expect(put.mock.calls).toStrictEqual([[{ host: 'gitlab', repository: REPOSITORY, default_branch: 'trunk' }]])
  })

  it('is named in the row\'s details beside the host and the token\'s kind', async () => {
    renderConnections([stored()])
    const row = within(await screen.findByTestId('connection-row-docs'))
    await userEvent.click(row.getByRole('button', { name: `Connection details for ${REPOSITORY}` }))
    expect(screen.getByRole('dialog', { name: 'Connection details' }))
      .toHaveTextContent(`GitLab · on ${INSTANCE} · GitLab project access token`)
  })
})
