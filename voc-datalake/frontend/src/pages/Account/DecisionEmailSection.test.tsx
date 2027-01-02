/**
 * Account → Preferences → "Agent decisions by email" (8.00.00, G258; api/decisionEmailApi.ts): hidden where the
 * deployment sends no email, off by default, a person's own switch that saves with the app's language, and a failed
 * save says so. The copy names the scope it is in and who gets the email there: the deployment's administrators outside
 * a workspace, the workspace's admins inside one. The server decides who gets an email at each send
 * (lambda/agents/decision_mail/recipients.py).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { parsedJson } from '@test/jsonText'
import { JUNIPER } from '@test/workspaceFixtures'

const fetchApi = vi.fn<(endpoint: string, options?: RequestInit) => Promise<unknown>>()
vi.mock('../../api/client', () => ({ fetchApi: (endpoint: string, options?: RequestInit) => fetchApi(endpoint, options) }))

const { default: DecisionEmailSection } = await import('./DecisionEmailSection')
const { decisionEmailChanges, normalizeDecisionEmail } = await import('../../api/decisionEmailApi')
const { setCurrentWorkspace } = await import('../../workspace/currentWorkspace')

const PATH = '/settings/my-decision-email'
const OFF = { available: true, enabled: false, language: 'en', updated_at: null }

/** The route as the mock answers it: `read` for the GET; a PUT stores its body over `OFF`, or fails. */
function answer(read: unknown, { saveFails = false } = {}) {
  fetchApi.mockImplementation((endpoint, options) => {
    if (endpoint !== PATH) return Promise.reject(new Error(`unexpected ${endpoint}`))
    if (options?.method !== 'PUT') return Promise.resolve(read)
    if (saveFails) return Promise.reject(new Error('API Error: 500'))
    const body = parsedJson(options.body)
    return Promise.resolve({ ...OFF, ...(typeof body === 'object' && body !== null ? body : {}) })
  })
}

const puts = (): unknown[] => fetchApi.mock.calls
  .filter(([endpoint, options]) => endpoint === PATH && options?.method === 'PUT')
  .map(([, options]) => parsedJson(options?.body))

beforeEach(() => {
  fetchApi.mockReset()
  act(() => { setCurrentWorkspace(null) })
})

describe('DecisionEmailSection', () => {
  it('is not shown where the deployment sends no email', async () => {
    answer({ ...OFF, available: false })
    const { container } = renderWithQueryClient(<DecisionEmailSection />)
    await waitFor(() => expect(fetchApi).toHaveBeenCalledWith(PATH, undefined))
    expect(container).toBeEmptyDOMElement()
  })

  it('is off by default and a person turns it on for themselves, in the app\'s language', async () => {
    answer(OFF)
    renderWithQueryClient(<DecisionEmailSection />)
    const toggle = await screen.findByRole('switch', { name: 'Email me when an agent run waits for my decision' })
    expect(toggle).not.toBeChecked()
    await userEvent.click(toggle)
    await waitFor(() => expect(puts()).toStrictEqual([{ enabled: true, language: 'en' }]))
    await waitFor(() => expect(toggle).toBeChecked())
  })

  it('outside a workspace, names the deployment\'s runs and administrators', async () => {
    answer({ ...OFF, enabled: true })
    renderWithQueryClient(<DecisionEmailSection />)
    expect(await screen.findByRole('switch')).toBeChecked()
    expect(screen.getByText(/agent run outside any workspace/i)).toBeInTheDocument()
    expect(screen.getByText(/deployment's administrators.*agents they own/i)).toBeInTheDocument()
    expect(screen.queryByText(/workspace's admins/i)).not.toBeInTheDocument()
  })

  it('inside a workspace, names that workspace and its admins', async () => {
    act(() => { setCurrentWorkspace(JUNIPER) })
    answer({ ...OFF, enabled: true })
    renderWithQueryClient(<DecisionEmailSection />)
    expect(await screen.findByRole('switch')).toBeChecked()
    expect(screen.getByText(/agent run in the Juniper Trail Co\. workspace/i)).toBeInTheDocument()
    expect(screen.getByText(/workspace's admins.*agents they own/i)).toBeInTheDocument()
    expect(screen.queryByText(/deployment's administrators/i)).not.toBeInTheDocument()
  })

  it('says when a save failed and keeps the stored choice', async () => {
    answer(OFF, { saveFails: true })
    renderWithQueryClient(<DecisionEmailSection />)
    await userEvent.click(await screen.findByRole('switch'))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not save')
    expect(screen.getByRole('switch')).not.toBeChecked()
  })
})

describe('decisionEmailApi', () => {
  it('reads a drifted answer as unavailable and off', () => {
    // (an absent `updated_at` stays absent: Zod leaves out an optional field the answer does not carry)
    expect(normalizeDecisionEmail({ available: 'yes', enabled: 1, language: 'xx' })).toStrictEqual(
      { available: false, enabled: false, language: 'en' })
    expect(normalizeDecisionEmail(null)).toStrictEqual(
      { available: false, enabled: false, language: 'en', updated_at: undefined })
  })

  it('sends the app language only when it is one of the UI languages', () => {
    expect(decisionEmailChanges(true, 'ja')).toStrictEqual({ enabled: true, language: 'ja' })
    expect(decisionEmailChanges(false, 'en-GB')).toStrictEqual({ enabled: false })
  })
})
