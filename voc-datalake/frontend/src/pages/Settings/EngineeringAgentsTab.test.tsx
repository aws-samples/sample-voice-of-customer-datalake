/**
 * Administration → Engineering agents (7.59.00, EngineeringAgentsTab.tsx): the hard cap (Agents › Spend's card), each
 * role's harness and model from the Registry's own read, linked to its Registry card, and the links to Connections,
 * Spend and the setup guide; each card an anchor a link may name.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { useConfigStore } from '../../store/configStore'
import { parseRegistry } from '../../api/engineeringRegistryApi'
import type { RegistryCard } from '../../api/engineeringRegistryApi'

const list = vi.fn<(connection: string) => Promise<RegistryCard[]>>()
vi.mock('../../api/engineeringRegistryApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/engineeringRegistryApi')>(),
  engineeringRegistryApi: { list: (connection: string) => list(connection) },
}))
vi.mock('../Agents/EngineeringHardCap', () => ({ EngineeringHardCap: () => <p data-testid="hard-cap">Hard cap</p> }))
// (7.615.00: the Kiro CLI card has its own tests, KiroKeyCard.test.tsx)
vi.mock('./KiroKeyCard', () => ({ default: () => <p data-testid="kiro-card">Kiro CLI</p> }))

const { default: EngineeringAgentsTab } = await import('./EngineeringAgentsTab')

/** A card as the Registry's parser reads it (its defaults for every field the tab does not read). */
function card(over: Record<string, unknown>): RegistryCard {
  const [parsed] = parseRegistry({ cards: [{ kind: 'role', id: 'fixer', base_role: 'fixer', title: 'Fixer',
    model: 'global.anthropic.claude-sonnet-5-5', model_choice: null, runs_on: 'native', skill: {}, ...over }] })
  if (parsed === undefined) throw new Error('unreadable card')
  return parsed
}

/** The list item that names `text`. */
const rowOf = (text: string) => screen.getByText(text).closest('li')

const renderTab = () => renderWithQueryClient(<TestRouter initialEntries={['/admin/agents']}><EngineeringAgentsTab /></TestRouter>)

/** Each role's "On Kiro" line, in order, once the tab has read the roles. */
async function kiroLines(): Promise<string[]> {
  renderTab()
  await screen.findByText('Fixer')
  return screen.getAllByRole('listitem').map((row) => row.textContent).filter((text) => text.includes('On Kiro'))
    .map((text) => text.replace(/^.*?(On Kiro)/, '$1').replace(/Change$/, ''))
}

beforeEach(() => {
  useConfigStore.setState((state) => ({ config: { ...state.config, apiEndpoint: 'https://api.example.com' } }))
  list.mockReset()
})

describe("the roles' models", () => {
  it('lists each role (no made card) with its harness and model, linked to its Registry card', async () => {
    list.mockResolvedValue([
      card({}),
      card({ id: 'coordinator', base_role: 'coordinator', runs_on: 'kiro', model_choice: 'auto' }),
      card({ kind: 'card', id: 'crd_1', title: 'My fixer', model_choice: 'opus' }),
    ])
    renderTab()
    await screen.findByText('Fixer')
    expect([rowOf('Fixer')?.textContent, rowOf('Run coordinator')?.textContent]).toStrictEqual([
      expect.stringMatching(/^FixerNative harness \(Bedrock\).*Role default \(.+\)Change$/), 'Run coordinatorKiro CLIAutoChange',
    ])
    expect(screen.getByRole('link', { name: 'Change the model of Fixer' })).toHaveAttribute('href', '/agents/registry/fixer')
    expect([screen.queryByText('My fixer'), list.mock.calls[0]]).toStrictEqual([null, ['']])
  })

  it('says when the roles cannot be read, with a retry', async () => {
    list.mockRejectedValue(new Error('boom'))
    renderTab()
    const user = userEvent.setup()
    expect(await screen.findByText("Couldn't read the roles' models.")).toBeInTheDocument()
    list.mockResolvedValue([card({})])
    await user.click(screen.getByRole('button', { name: /retry|try again/i }))
    expect(await screen.findByText('Fixer')).toBeInTheDocument()
  })

  it("says each role's Kiro main and backup under the key's listing, or that it stays native (7.615.00)", async () => {
    const defaults = { main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5' }
    list.mockResolvedValue([
      card({ kiro: { defaults, main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5', not_listed: [], on_kiro: true,
        listed_at: '2026-12-18T05:00:00+00:00' } }),
      card({ id: 'mapper', base_role: 'mapper', title: 'Mapper', kiro: { defaults: { main: 'claude-haiku-5.5',
        backup: 'claude-sonnet-5.5' }, main: 'claude-haiku-5.5', backup: null, not_listed: ['claude-sonnet-5.5'], on_kiro: true,
        listed_at: null } }),
      // (a key stored and listed, its list naming neither of the builder's two)
      card({ id: 'builder', base_role: 'builder', title: 'Builder', kiro: { defaults, main: null, backup: null,
        not_listed: ['claude-sonnet-5.5', 'claude-opus-5.5'], on_kiro: false, listed_at: '2026-12-18T05:00:00+00:00',
        key_set: true } }),
    ])
    expect(await kiroLines()).toStrictEqual([
      'On Kiro: claude-sonnet-5.5, backup claude-opus-5.5',
      'On Kiro: claude-haiku-5.5 (its backup is not listed)',
      "On Kiro: neither claude-sonnet-5.5 nor claude-opus-5.5 is in this key's list, so it runs on the native harness"])
  })

  it("tells no key from a key not listed yet from a listing without the role's models (O6, 12-18)", async () => {
    const defaults = { main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5' }
    const off = { defaults, main: null, backup: null, not_listed: ['claude-sonnet-5.5', 'claude-opus-5.5'], on_kiro: false }
    list.mockResolvedValue([
      card({ kiro: { ...off, listed_at: null, key_set: false } }),
      card({ id: 'mapper', base_role: 'mapper', title: 'Mapper', kiro: { ...off, listed_at: null, key_set: true } }),
      card({ id: 'builder', base_role: 'builder', title: 'Builder',
        kiro: { ...off, listed_at: '2026-12-18T05:00:00+00:00', key_set: true } }),
    ])
    expect(await kiroLines()).toStrictEqual([
      'On Kiro: no Kiro key is stored, so it runs on the native harness',
      "On Kiro: this key's models haven't been listed yet, so it runs on the native harness",
      "On Kiro: neither claude-sonnet-5.5 nor claude-opus-5.5 is in this key's list, so it runs on the native harness"])
  })
})

describe('the rest of the tab', () => {
  it('holds the hard cap and the links to Connections, Spend and the setup guide, each card an anchor', () => {
    list.mockResolvedValue([])
    renderTab()
    expect(screen.getByTestId('hard-cap')).toBeInTheDocument()
    const links = ['Agent orchestration › Connections', 'Agent orchestration › Spend', 'Setup guide']
    expect(links.map((name) => screen.getByRole('link', { name }).getAttribute('href'))).toStrictEqual(['/agents/connections', '/agents/spend', '/agents/setup'])
    expect(['hard-cap', 'models', 'kiro', 'connections'].map((id) => document.getElementById(`admin-card-${id}`)?.tabIndex))
      .toStrictEqual([-1, -1, -1, -1])
    expect(screen.getByTestId('kiro-card')).toBeInTheDocument()
  })
})
