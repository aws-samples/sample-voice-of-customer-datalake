/**
 * @fileoverview Administration → Users → "Participant email": the stored settings, the read-only
 * company domains (edited in Boards, linked), the read-only email and board lines, and an
 * admin-only partial save that never sends the domains; and the daily limits (8.00.00, DailyCapFields): outside a
 * workspace the deployment's administrators also set the most one workspace's limit may be (`workspace_daily_max`),
 * and in a workspace its own limit is capped at that maximum (`daily_send_max`): the input's `max`, a larger value
 * never saved, and the API's 400 shown under the field.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { asRecord } from '../../api/wireRecord'
import { adminFlag, fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { SETTINGS_VIEW } from '../Participants/participants-fixtures'
import { parsedJson } from '@test/jsonText'
import { ApiError } from '../../lib/errors'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { ACME } from '../../test/workspaceFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

const { default: ParticipantSettingsCard } = await import('./ParticipantSettingsCard')

const renderCard = () => renderWithQueryClient(<TestRouter><ParticipantSettingsCard /></TestRouter>)

const saves = () => fetchApi.mock.calls.filter(([path, options]) => path === '/participants/settings' && options?.method === 'PUT')

type User = ReturnType<typeof userEvent.setup>

/** The number field named `name` once it can be edited, cleared and given `value`. */
async function retype(user: User, name: RegExp, value: string): Promise<HTMLElement> {
  const field = await screen.findByRole('spinbutton', { name })
  await waitFor(() => expect(field).toBeEnabled())
  await user.clear(field)
  await user.type(field, value)
  return field
}

/** Save, then the one PUT's body. */
async function savedBody(user: User): Promise<unknown> {
  await user.click(screen.getByRole('button', { name: /save/i }))
  await waitFor(() => expect(saves()).toHaveLength(1))
  return parsedJson(saves()[0]?.[1]?.body)
}

beforeEach(() => {
  resetFetchApi()
  adminFlag.isAdmin = true
  routeFetchApi({
    'GET /participants/settings': () => SETTINGS_VIEW,
    'PUT /participants/settings': (body) => ({ settings: { ...SETTINGS_VIEW.settings, ...asRecord(body) } }),
  })
})

describe('the participant settings card', () => {
  it('shows whether email is configured and the board link', async () => {
    renderCard()
    expect(await screen.findByText('configured')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'https://voc.example.com/board' })).toBeInTheDocument()
  })

  it('says email is not configured and the board is not deployed when the server says so', async () => {
    routeFetchApi({ 'GET /participants/settings': () => ({ ...SETTINGS_VIEW, email_enabled: false, board_enabled: false }) })
    renderCard()
    expect(await screen.findByText(/not configured \(deploy with an email sender address\)/)).toBeInTheDocument()
    expect(screen.getByText('not deployed')).toBeInTheDocument()
  })

  it('shows the company domains read-only and links to their card to edit them', async () => {
    renderCard()
    expect(await screen.findByText(/Company domains: example\.com\./)).toBeInTheDocument()
    expect(screen.queryByRole('textbox', { name: /company email domains/i })).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Edit them under Company domains' })).toHaveAttribute('href', '/admin/access/boards#domains')
  })

  it('saves the external-people switch, the cap and the sender name, never the domains', async () => {
    const user = userEvent.setup()
    renderCard()
    await user.click(await screen.findByRole('switch', { name: /allow participants outside/i }))
    await retype(user, /daily send limit/i, '200')
    expect(await savedBody(user)).toStrictEqual({
      allow_external_people: false, daily_send_cap: 200, sender_name: 'Example Air',
    })
  })

  it('says "Saved" after a save that changes the stored version (the form reloads with it)', async () => {
    const user = userEvent.setup()
    const stored = new Map([['view', SETTINGS_VIEW]])
    routeFetchApi({
      'GET /participants/settings': () => stored.get('view'),
      'PUT /participants/settings': (body) => {
        const settings = { ...SETTINGS_VIEW.settings, ...asRecord(body), updated_at: '2026-10-26T00:00:00Z' }
        stored.set('view', { ...SETTINGS_VIEW, settings })
        return { settings }
      },
    })
    renderCard()
    await user.clear(await screen.findByRole('textbox', { name: /sender name/i }))
    await user.type(screen.getByRole('textbox', { name: /sender name/i }), 'Acme')
    await user.click(screen.getByRole('button', { name: /save/i }))
    expect(await screen.findByText('Saved')).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /sender name/i })).toHaveDisplayValue('Acme')
  })

  it('will not save a cap outside 1 to 5000', async () => {
    const user = userEvent.setup()
    renderCard()
    await retype(user, /daily send limit/i, '9000')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it('will not save an empty sender name (the API refuses it)', async () => {
    const user = userEvent.setup()
    renderCard()
    const sender = await screen.findByRole('textbox', { name: /sender name/i })
    await user.clear(sender)
    await user.type(sender, '   ')
    expect(sender).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it('is read-only for a non-admin', async () => {
    adminFlag.isAdmin = false
    renderCard()
    expect(await screen.findByRole('textbox', { name: /sender name/i })).toBeDisabled()
    expect(screen.queryByRole('button', { name: /save/i })).not.toBeInTheDocument()
  })
})

const DEPLOYMENT_VIEW = { ...SETTINGS_VIEW, settings: { ...SETTINGS_VIEW.settings, workspace_daily_max: 1000 } }
const WORKSPACE_VIEW = { ...SETTINGS_VIEW, settings: { ...SETTINGS_VIEW.settings, daily_send_cap: 300, daily_send_max: 800 } }
const WORKSPACE_MAX = /workspace daily maximum/i
const DAILY_LIMIT = /daily send limit/i

describe('the daily limits outside a workspace', () => {
  beforeEach(() => {
    routeFetchApi({ 'GET /participants/settings': () => DEPLOYMENT_VIEW, 'PUT /participants/settings': () => DEPLOYMENT_VIEW })
  })

  it("lets the deployment's administrators set the workspace daily maximum, saved with the rest", async () => {
    const user = userEvent.setup()
    renderCard()
    expect(await screen.findByRole('spinbutton', { name: WORKSPACE_MAX })).toHaveDisplayValue('1000')
    expect(await retype(user, WORKSPACE_MAX, '1500')).toHaveAttribute('max', '5000')
    expect(await savedBody(user)).toStrictEqual({
      allow_external_people: true, daily_send_cap: 500, sender_name: 'Example Air', workspace_daily_max: 1500,
    })
  })

  it('will not save a maximum outside 1 to 5000', async () => {
    const user = userEvent.setup()
    renderCard()
    expect(await retype(user, WORKSPACE_MAX, '6000')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it('shows no maximum to someone who is not an administrator', async () => {
    adminFlag.isAdmin = false
    renderCard()
    expect(await screen.findByRole('spinbutton', { name: DAILY_LIMIT })).toBeDisabled()
    expect(screen.queryByRole('spinbutton', { name: WORKSPACE_MAX })).not.toBeInTheDocument()
  })
})

describe('the daily limit in a workspace', () => {
  const inWorkspace = (put: () => unknown) => {
    setCurrentWorkspace(ACME)
    routeFetchApi({
      'GET /me/workspaces/current': () => ({ workspace: ACME }),
      'GET /participants/settings': () => WORKSPACE_VIEW,
      'PUT /participants/settings': put,
    })
  }

  afterEach(() => setCurrentWorkspace(null))

  it("caps the limit at the deployment's maximum and shows no maximum field", async () => {
    inWorkspace(() => WORKSPACE_VIEW)
    renderCard()
    expect(await screen.findByRole('spinbutton', { name: DAILY_LIMIT })).toHaveAttribute('max', '800')
    expect(screen.getByText(/from 1 to 800: the most the deployment allows a workspace/)).toBeInTheDocument()
    expect(screen.queryByRole('spinbutton', { name: WORKSPACE_MAX })).not.toBeInTheDocument()
  })

  it("will not save a limit above the deployment's maximum", async () => {
    inWorkspace(() => WORKSPACE_VIEW)
    const user = userEvent.setup()
    renderCard()
    expect(await retype(user, DAILY_LIMIT, '900')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it("shows the API's refusal of a limit under the field", async () => {
    inWorkspace(() => {
      throw new ApiError(400, 'daily_send_cap must be a whole number from 1 to 800 in a workspace')
    })
    const user = userEvent.setup()
    renderCard()
    await retype(user, DAILY_LIMIT, '700')
    expect(await savedBody(user)).toStrictEqual({ allow_external_people: true, daily_send_cap: 700, sender_name: 'Example Air' })
    expect(await screen.findByText(/can be at most 800, the deployment's maximum for a workspace/)).toBeInTheDocument()
  })
})
