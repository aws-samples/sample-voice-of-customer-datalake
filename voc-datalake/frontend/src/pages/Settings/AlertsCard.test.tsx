/**
 * @fileoverview Administration → System → Logs → Alerts card: admin-only, switch on/off,
 * recipients with their confirmation state, and refusals shown in words.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import { ApiError } from '../../lib/errors'
import type { AlertsStatus } from '../../api/alertsApi'
import AlertsCard from './AlertsCard'

const auth = vi.hoisted(() => ({ isAdmin: true, isPlatformAdmin: true }))
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(), useIsAdmin: () => auth.isAdmin, useIsPlatformAdmin: () => auth.isPlatformAdmin,
}))

const api = vi.hoisted(() => ({
  get: vi.fn<() => Promise<AlertsStatus>>(),
  setEnabled: vi.fn<(enabled: boolean) => Promise<unknown>>(),
  addRecipient: vi.fn<(email: string) => Promise<unknown>>(),
  removeRecipient: vi.fn<(email: string) => Promise<unknown>>(),
}))
vi.mock('../../api/alertsApi', () => ({ alertsApi: api, alertsKey: () => ['logs', 'alerts'] }))

function status(overrides: Partial<AlertsStatus> = {}): AlertsStatus {
  return {
    configured: true, enabled: false, alarms: [], expected_alarm_count: 9, billed_metric_count: 11,
    subscribers: [], max_subscribers: 10, ...overrides,
  }
}

describe('AlertsCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    auth.isAdmin = true
    auth.isPlatformAdmin = true
    api.get.mockResolvedValue(status())
    api.setEnabled.mockResolvedValue({ success: true })
    api.addRecipient.mockResolvedValue({ success: true })
    api.removeRecipient.mockResolvedValue({ success: true })
  })

  it('renders nothing and asks nothing for a non-admin', () => {
    auth.isAdmin = false
    const { container } = renderWithQueryClient(<AlertsCard />)
    expect(container).toBeEmptyDOMElement()
    expect(api.get).not.toHaveBeenCalled()
  })

  describe('for an administrator outside platform-admins', () => {
    beforeEach(() => {
      auth.isPlatformAdmin = false
      api.get.mockResolvedValue(status({ enabled: true, subscribers: [{ email: 'ops@example.com', status: 'confirmed' }] }))
    })

    it('shows the alerts read-only, saying who may change them', async () => {
      renderWithQueryClient(<AlertsCard />)
      expect(await screen.findByRole('switch', { name: /Email alerts/ })).toBeDisabled()
      expect(screen.getByText(/Only platform admins can change alerting/)).toBeInTheDocument()
    })

    it('lists the recipients with no way to remove or add one', async () => {
      renderWithQueryClient(<AlertsCard />)
      expect(await screen.findByText('ops@example.com')).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /Remove/ })).not.toBeInTheDocument()
      expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
    })
  })

  it('names the platform-admin rule when the server refuses a change with 403', async () => {
    api.setEnabled.mockRejectedValue(new ApiError(403, 'Platform admin access required'))
    const user = userEvent.setup()
    renderWithQueryClient(<AlertsCard />)
    await user.click(await screen.findByRole('switch', { name: /Email alerts/ }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/Only platform admins can change alerting/)
  })

  it('shows alerting off with the alarm count and the monthly cost it would add', async () => {
    renderWithQueryClient(<AlertsCard />)
    const toggle = await screen.findByRole('switch', { name: /Email alerts/ })
    expect(toggle).not.toBeChecked()
    expect(screen.getByText('Off')).toBeInTheDocument()
    expect(screen.getByText(/9 alarms, about US\$1\.10 per month/)).toBeInTheDocument()
  })

  it('turns alerting on through the API when the switch is flipped', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<AlertsCard />)
    await user.click(await screen.findByRole('switch', { name: /Email alerts/ }))
    expect(api.setEnabled).toHaveBeenCalledWith(true)
  })

  it('says next to an on switch that turning it off deletes the alarms', async () => {
    api.get.mockResolvedValue(status({ enabled: true, subscribers: [{ email: 'ops@example.com', status: 'confirmed' }] }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByText(/Turning alerts off deletes the alarms/)).toBeInTheDocument()
  })

  it('warns when alerting is on but no recipient has confirmed', async () => {
    api.get.mockResolvedValue(status({ enabled: true, subscribers: [{ email: 'ops@example.com', status: 'pending' }] }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByText(/nobody is notified/)).toBeInTheDocument()
    expect(screen.getByText('Pending confirmation')).toBeInTheDocument()
  })

  it('lists confirmed and pending recipients and removes one', async () => {
    const user = userEvent.setup()
    api.get.mockResolvedValue(status({ subscribers: [
      { email: 'a@example.com', status: 'confirmed' }, { email: 'b@example.com', status: 'pending' },
    ] }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByText('Confirmed')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Remove b@example.com' }))
    expect(api.removeRecipient).toHaveBeenCalledWith('b@example.com')
  })

  it('adds a trimmed address and clears the field', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<AlertsCard />)
    const input = await screen.findByLabelText('Email address')
    await user.type(input, '  ops@example.com ')
    await user.click(screen.getByRole('button', { name: 'Add' }))
    expect(api.addRecipient).toHaveBeenCalledWith('ops@example.com')
    await waitFor(() => expect(input).toHaveValue(''))
  })

  it('explains a 409 on removing a recipient that has not confirmed', async () => {
    const user = userEvent.setup()
    api.get.mockResolvedValue(status({ subscribers: [{ email: 'b@example.com', status: 'pending' }] }))
    api.removeRecipient.mockRejectedValue(new ApiError(409, 'pending'))
    renderWithQueryClient(<AlertsCard />)
    await user.click(await screen.findByRole('button', { name: 'Remove b@example.com' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/has not confirmed yet/)
  })

  it('disables adding at the recipient limit', async () => {
    api.get.mockResolvedValue(status({
      max_subscribers: 1, subscribers: [{ email: 'a@example.com', status: 'confirmed' }],
    }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByLabelText('Email address')).toBeDisabled()
    expect(screen.getByText('Limit reached (1 recipients).')).toBeInTheDocument()
  })

  it('says so when the deployment has no alert targets', async () => {
    api.get.mockResolvedValue(status({ configured: false }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Alerting is not available on this deployment.')
    expect(screen.queryByRole('switch')).not.toBeInTheDocument()
  })
})

describe('AlertsCard: the alarm set short of what alerting makes', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    auth.isAdmin = true
    auth.isPlatformAdmin = true
    api.setEnabled.mockResolvedValue({ success: true })
  })

  it('says how many alarms are set up and adds the missing ones by saving alerting on again', async () => {
    api.get.mockResolvedValue(status({ enabled: true, alarms: [{ name: 'a', state: 'OK' }], expected_alarm_count: 3 }))
    const user = userEvent.setup()
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByText(/1 of the 3 alarms are set up/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Add the missing alarms' }))
    await waitFor(() => { expect(api.setEnabled).toHaveBeenCalledWith(true) })
  })

  it('says nothing with every alarm there, or with alerting off', async () => {
    const all = Array.from({ length: 3 }, (_, i) => ({ name: `a${String(i)}`, state: 'OK' }))
    api.get.mockResolvedValue(status({ enabled: true, alarms: all, expected_alarm_count: 3 }))
    const { unmount } = renderWithQueryClient(<AlertsCard />)
    await screen.findByRole('switch', { name: /Email alerts/ })
    expect(screen.queryByText(/alarms are set up/)).toBeNull()
    unmount()
    api.get.mockResolvedValue(status({ enabled: false, alarms: [], expected_alarm_count: 3 }))
    renderWithQueryClient(<AlertsCard />)
    await screen.findByRole('switch', { name: /Email alerts/ })
    expect(screen.queryByText(/alarms are set up/)).toBeNull()
  })

  it('offers the add only to a platform admin', async () => {
    auth.isPlatformAdmin = false
    api.get.mockResolvedValue(status({ enabled: true, alarms: [], expected_alarm_count: 2 }))
    renderWithQueryClient(<AlertsCard />)
    expect(await screen.findByText(/0 of the 2 alarms are set up/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add the missing alarms' })).toBeNull()
  })
})
