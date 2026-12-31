/**
 * @fileoverview "Participant email"'s daily limits (8.00.00, DailyCapFields): outside a workspace the deployment's
 * administrators also set the most one workspace's limit may be (`workspace_daily_max`); in a workspace its own
 * limit is capped at that maximum (`daily_send_max`): the input's `max`, a larger value never saved, and the API's
 * 400 shown under the field.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { adminFlag, fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { parsedJson } from '@test/jsonText'
import { ApiError } from '../../lib/errors'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { ACME } from '../../test/workspaceFixtures'
import { SETTINGS_VIEW } from '../Participants/participants-fixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

const { default: ParticipantSettingsCard } = await import('./ParticipantSettingsCard')

const renderCard = () => renderWithQueryClient(<TestRouter><ParticipantSettingsCard /></TestRouter>)
const saves = () => fetchApi.mock.calls.filter(([path, options]) => path === '/participants/settings' && options?.method === 'PUT')

const DEPLOYMENT_VIEW = { ...SETTINGS_VIEW, settings: { ...SETTINGS_VIEW.settings, workspace_daily_max: 1000 } }
const WORKSPACE_VIEW = { ...SETTINGS_VIEW, settings: { ...SETTINGS_VIEW.settings, daily_send_cap: 300, daily_send_max: 800 } }

beforeEach(() => {
  resetFetchApi()
  adminFlag.isAdmin = true
})

afterEach(() => setCurrentWorkspace(null))

describe('outside a workspace', () => {
  beforeEach(() => {
    routeFetchApi({
      'GET /participants/settings': () => DEPLOYMENT_VIEW,
      'PUT /participants/settings': () => DEPLOYMENT_VIEW,
    })
  })

  it("lets the deployment's administrators set the workspace daily maximum, saved with the rest", async () => {
    const user = userEvent.setup()
    renderCard()
    const maximum = await screen.findByRole('spinbutton', { name: /workspace daily maximum/i })
    expect(maximum).toHaveDisplayValue('1000')
    expect(maximum).toHaveAttribute('max', '5000')
    await user.clear(maximum)
    await user.type(maximum, '1500')
    await user.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(saves()).toHaveLength(1))
    expect(parsedJson(saves()[0]?.[1]?.body)).toStrictEqual({
      allow_external_people: true, daily_send_cap: 500, sender_name: 'Example Air', workspace_daily_max: 1500,
    })
  })

  it('will not save a maximum outside 1 to 5000', async () => {
    const user = userEvent.setup()
    renderCard()
    const maximum = await screen.findByRole('spinbutton', { name: /workspace daily maximum/i })
    await user.clear(maximum)
    await user.type(maximum, '6000')
    expect(maximum).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it('shows no maximum to someone who is not an administrator', async () => {
    adminFlag.isAdmin = false
    renderCard()
    expect(await screen.findByRole('spinbutton', { name: /daily send limit/i })).toBeDisabled()
    expect(screen.queryByRole('spinbutton', { name: /workspace daily maximum/i })).not.toBeInTheDocument()
  })
})

describe('in a workspace', () => {
  beforeEach(() => {
    setCurrentWorkspace(ACME)
  })

  const routes = (put: () => unknown) => routeFetchApi({
    'GET /me/workspaces/current': () => ({ workspace: ACME }),
    'GET /participants/settings': () => WORKSPACE_VIEW,
    'PUT /participants/settings': put,
  })

  it("caps the limit at the deployment's maximum and shows no maximum field", async () => {
    routes(() => WORKSPACE_VIEW)
    renderCard()
    const cap = await screen.findByRole('spinbutton', { name: /daily send limit/i })
    expect(cap).toHaveAttribute('max', '800')
    expect(screen.getByText(/from 1 to 800: the most the deployment allows a workspace/)).toBeInTheDocument()
    expect(screen.queryByRole('spinbutton', { name: /workspace daily maximum/i })).not.toBeInTheDocument()
  })

  it("will not save a limit above the deployment's maximum", async () => {
    routes(() => WORKSPACE_VIEW)
    const user = userEvent.setup()
    renderCard()
    const cap = await screen.findByRole('spinbutton', { name: /daily send limit/i })
    await waitFor(() => expect(cap).toBeEnabled())
    await user.clear(cap)
    await user.type(cap, '900')
    expect(cap).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: /save/i })).toBeDisabled()
  })

  it("shows the API's refusal of a limit under the field", async () => {
    routes(() => {
      throw new ApiError(400, 'daily_send_cap must be a whole number from 1 to 800 in a workspace')
    })
    const user = userEvent.setup()
    renderCard()
    const cap = await screen.findByRole('spinbutton', { name: /daily send limit/i })
    await waitFor(() => expect(cap).toBeEnabled())
    await user.clear(cap)
    await user.type(cap, '700')
    await user.click(screen.getByRole('button', { name: /save/i }))
    expect(await screen.findByText(/can be at most 800, the deployment's maximum for a workspace/)).toBeInTheDocument()
    expect(parsedJson(saves()[0]?.[1]?.body)).toStrictEqual({
      allow_external_people: true, daily_send_cap: 700, sender_name: 'Example Air',
    })
  })
})
