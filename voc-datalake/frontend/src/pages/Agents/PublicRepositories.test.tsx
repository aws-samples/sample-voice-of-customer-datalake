/**
 * @fileoverview Any public GitHub repository on Agents → Connections (7.57.00): Add a public repository searches GitHub
 * on the server and shows each result's stars, licence, Archived badge and last push, with Connect read-only (the POST
 * with the repository; one already connected says so); a public repository read only is a row of its own card (its
 * badge, the "stays in VoC" note, no CI to attest) with the guided Contribute to ‹upstream›: two steps whose statuses
 * follow the connections (fork it on GitHub's own fork page, in a new tab; let the agents push to the fork, whose dialog
 * needs the licence ticked, as GitHub answers it now (7.58.01), before it asks the server and then goes to the App's
 * install page), and a summary with the
 * real names; an archived repository or one with no licence holds step 2; a fork's row says its upstream, its owner and
 * its runs' one-click outcome, and (7.58.00) only the owner acknowledges a changed upstream licence, read live.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { fetchApi, resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { stubLocationAssign } from '@test/location'
import { appConnection, githubApp } from '@test/githubAppFixtures'
import { ApiError } from '../../lib/errors'
import { publicRepositoriesKeys } from '../../api/publicRepositoriesApi'
import type { RouteHandler } from '@test/fetchApiRoutes'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { EngineeringConnections } = await import('./EngineeringConnections')

const LIST = 'GET /agents/engineering/connections'
const APPS = 'GET /agents/engineering/github-apps'
const SEARCH = 'GET /agents/engineering/public-repositories?q=lint'
const CONNECT = 'POST /agents/engineering/public-connections'
const FORK = 'POST /agents/engineering/connections/lint-kit/fork'

const result = (repository: string, fields: Record<string, unknown> = {}) => ({
  repository, description: 'A small, fast linter.', stars: 1240, licence: { spdx: 'MIT', name: 'MIT License' },
  archived: false, pushed_at: '2026-11-17T10:00:00Z', default_branch: 'main', html_url: `https://github.com/${repository}`,
  fork: false, connected: null, ...fields,
})

const publicRead = (fields: Record<string, unknown> = {}) => ({
  ...appConnection('lint-kit', 'open-tools/lint-kit'), repository_private: false, kind: 'public_read',
  credential: { kind: 'public_read', set: true, app_id: '271828', installation_id: '31415926', expires_at: null },
  public: { stars: 1240, licence: 'MIT', archived: false, pushed_at: '2026-11-17T10:00:00Z' }, fork: null, ...fields,
})

const forkOf = (fork: Record<string, unknown> = {}) => ({
  ...appConnection('lint-kit-fork', 'alice/lint-kit'), repository_private: false, kind: 'fork',
  fork: { upstream: 'open-tools/lint-kit', upstream_connection: 'lint-kit', upstream_default_branch: 'main', owner: 'alice',
    owned_by_me: true, licence: 'MIT', account: 'alice', account_type: 'User', ...fork },
})

/** The live licence read (GitHub's answer for the upstream's name), its licence `spdx`. */
const live = (spdx: string | null) => () => ({ repositories: [result('open-tools/lint-kit', {
  licence: spdx === null ? null : { spdx, name: spdx } })] })
const LIVE = 'GET /agents/engineering/public-repositories?q=open-tools%2Flint-kit'

function renderConnections(routes: Record<string, RouteHandler> = {}, connections: unknown[] = [], apps: unknown[] = [githubApp()],
  client = createTestQueryClient()) {
  routeFetchApi({ [LIST]: () => ({ connections, limit: 20 }), [APPS]: () => ({ apps, limit: 5 }), ...routes }, { missStatus: 500 })
  renderWithQueryClient(<TestRouter><EngineeringConnections /></TestRouter>, client)
}

async function search(text = 'lint') {
  const picker = within(await screen.findByRole('region', { name: 'Add a public repository' }))
  await userEvent.type(picker.getByLabelText('Repository'), text)
  await userEvent.click(picker.getByRole('button', { name: 'Search' }))
  return picker
}

beforeEach(() => { resetFetchApi() })

describe('Add a public repository', () => {
  it('searches on the server and shows each result\'s stars, licence, archived state and last push', async () => {
    renderConnections({ [SEARCH]: () => ({ repositories: [result('open-tools/lint-kit'),
      result('open-tools/old-cli', { archived: true, licence: null, stars: 1 })], query: 'lint' }) })
    await search()
    const found = within(await screen.findByRole('list', { name: 'Public repositories found' }))
    const kit = within(found.getByTestId('public-result-open-tools/lint-kit'))
    expect([kit.getByText('1,240 stars'), kit.getByText('Licence MIT'), kit.getByText(/^Last push/)]).toHaveLength(3)
    expect(kit.queryByText('Archived')).toBeNull()
    const old = within(found.getByTestId('public-result-open-tools/old-cli'))
    expect([old.getByText('Archived'), old.getByText('No licence'), old.getByText('1 star')]).toHaveLength(3)
    expect(kit.getByRole('link', { name: /open-tools\/lint-kit/ })).toHaveAttribute('rel', 'noopener noreferrer')
  })

  it('connects a result read-only with its repository, and says so', async () => {
    renderConnections({
      [SEARCH]: () => ({ repositories: [result('open-tools/lint-kit')], query: 'lint' }),
      [CONNECT]: () => ({ connection: publicRead(), created: true, issues: null }),
    })
    await search()
    await userEvent.click(await screen.findByRole('button', { name: 'Connect read-only open-tools/lint-kit' }))
    await waitFor(() => { expect(sentFetchApiBody('/agents/engineering/public-connections', 'POST')).toStrictEqual({ repository: 'open-tools/lint-kit' }) })
    expect(await screen.findByText('open-tools/lint-kit is connected read-only.')).toBeInTheDocument()
  })

  it('refreshes an earlier search too when the person searched again while the connect ran (frontend-14)', async () => {
    const client = createTestQueryClient({ gcTime: 60_000 })
    const gate: { open: (answer: unknown) => void } = { open: () => {} }
    const connected = new Promise<unknown>((resolve) => { gate.open = resolve })
    renderConnections({
      [SEARCH]: () => ({ repositories: [result('open-tools/lint-kit')], query: 'lint' }),
      'GET /agents/engineering/public-repositories?q=notes': () => ({ repositories: [], query: 'notes' }),
      [CONNECT]: () => connected,
    }, [], [githubApp()], client)
    const picker = await search()
    await userEvent.click(await screen.findByRole('button', { name: 'Connect read-only open-tools/lint-kit' }))
    await userEvent.clear(picker.getByLabelText('Repository'))
    await search('notes')
    gate.open({ connection: publicRead(), created: true, issues: null })
    expect(await screen.findByText('open-tools/lint-kit is connected read-only.')).toBeInTheDocument()
    expect(client.getQueryState(publicRepositoriesKeys.search('lint'))?.isInvalidated).toBe(true)
  })

  it('offers no Connect for a repository already connected, and says a refusal in the server\'s words', async () => {
    renderConnections({
      [SEARCH]: () => ({ repositories: [result('open-tools/lint-kit', { connected: 'lint-kit' }), result('sample-labs/notes')],
        query: 'lint' }),
      [CONNECT]: () => { throw new ApiError(404, 'sample-labs/notes is not a public repository GitHub has') },
    })
    await search()
    const kit = within(await screen.findByTestId('public-result-open-tools/lint-kit'))
    expect([kit.getByText('Connected'), kit.queryByRole('button')]).toStrictEqual([kit.getByText('Connected'), null])
    await userEvent.click(screen.getByRole('button', { name: 'Connect read-only sample-labs/notes' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('sample-labs/notes is not a public repository GitHub has')
  })

  it('says why nothing can be searched while the deployment has no App installation to read with', async () => {
    renderConnections({ [SEARCH]: () => { throw new ApiError(409, 'Connect GitHub first: public repositories are read with your GitHub App') } })
    await search()
    expect(await screen.findByRole('alert')).toHaveTextContent('Connect GitHub first')
  })

  it('is not offered before the deployment has a GitHub App', async () => {
    renderConnections({}, [], [])
    await screen.findByRole('region', { name: 'Connect GitHub' })
    expect(screen.queryByRole('region', { name: 'Add a public repository' })).toBeNull()
  })
})

describe('a public repository read only', () => {
  it('is a row of its own card: its badge, what stays in VoC, and no CI to attest', async () => {
    renderConnections({}, [publicRead()])
    const row = within(await screen.findByTestId('public-row-lint-kit'))
    expect([row.getByText('Read-only (public)'), row.getByText(/stay in VoC: nothing is written to GitHub/)]).toHaveLength(2)
    expect([row.queryByText('CI not attested'), row.queryByRole('button', { name: /Attest CI/ })]).toStrictEqual([null, null])
    expect(screen.getByTestId('connections-status')).toHaveTextContent('1 public repository read only')
    expect(screen.getByTestId('connections-status')).not.toHaveTextContent('CI attested')
  })

  it.each([
    ['no licence', { stars: 3, licence: null, archived: false, pushed_at: null },
      'No licence: the repository can\'t be contributed to through the platform.'],
    ['archived', { stars: 3, licence: 'MIT', archived: true, pushed_at: null }, 'Archived: the repository takes no contributions.'],
  ])('holds step 2 of contributing to a repository with %s, and says why', async (_, facts, why) => {
    renderConnections({}, [publicRead({ public: facts })])
    const card = within(await screen.findByTestId('contribute-card-lint-kit'))
    expect(card.getByRole('status')).toHaveTextContent(why)
    const button = card.getByRole('button', { name: 'Install the App on your fork' })
    expect(button).toHaveAttribute('aria-disabled', 'true')
    expect(button).toHaveAccessibleDescription(why)
    await userEvent.click(button)
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})

describe('Contribute to ‹upstream›, the guided setup', () => {
  const links = { fork_url: 'https://github.com/open-tools/lint-kit/fork',
    install_url: 'https://github.com/apps/voc-agents-3f9a2c/installations/new?state=f1', expires_at: 'later', app_id: '271828' }
  const CARD = { name: 'Contribute to open-tools/lint-kit' }

  async function cardOf() {
    return within(await screen.findByRole('region', CARD))
  }

  /** The card's steps' titles and statuses, in order. */
  function statuses() {
    const card = within(screen.getByRole('region', CARD))
    expect(card.queryByTestId('contribute-step-3')).toBeNull()   // (7.58.00: the app never opens it itself)
    return [1, 2].map((n) => {
      const step = within(card.getByTestId(`contribute-step-${n}`))
      return [step.getByText(/^\d\. /).textContent, step.getByText(/^(Done|To do)$/).textContent]
    })
  }

  async function openStep2() {
    await userEvent.click((await cardOf()).getByRole('button', { name: 'Install the App on your fork' }))
    return within(screen.getByRole('dialog', { name: 'Contribute to open-tools/lint-kit' }))
  }

  it('starts with the fork to make on GitHub\'s own fork page, in a new tab, and says whose is what', async () => {
    renderConnections({}, [publicRead()])
    const card = await cardOf()
    expect(card.getByText('The upstream is open-tools\'s; the fork and its pull requests are yours.')).toBeInTheDocument()
    expect(statuses()).toStrictEqual([['1. Fork it on GitHub', 'To do'], ['2. Let the agents push to your fork', 'To do']])
    const forkLink = card.getByRole('link', { name: 'Fork on GitHub (opens in a new tab)' })
    expect([forkLink.getAttribute('href'), forkLink.getAttribute('target'), forkLink.getAttribute('rel')])
      .toStrictEqual(['https://github.com/open-tools/lint-kit/fork', '_blank', 'noopener noreferrer'])
    expect([...card.getByTestId('contribute-summary').querySelectorAll('li')].map((line) => line.textContent)).toStrictEqual([
      'Reads: open-tools/lint-kit (public, read-only).',
      'Agents push to: your fork, once it is connected.',
      'Pull requests to open-tools/lint-kit come from you: the run ends with a one-click link, and you click Create on GitHub.',
    ])
  })

  it('marks steps 1 and 2 done once the fork is connected, and names the fork and its account', async () => {
    renderConnections({}, [publicRead(), forkOf({ account: 'my-org', account_type: 'Organization' })])
    const card = await cardOf()
    expect(statuses().map(([, status]) => status)).toStrictEqual(['Done', 'Done'])
    expect([card.queryByRole('link', { name: /Fork on GitHub/ }), card.queryByRole('button', { name: 'Install the App on your fork' })])
      .toStrictEqual([null, null])
    expect([...card.getByTestId('contribute-summary').querySelectorAll('li')].map((line) => line.textContent)).toStrictEqual([
      'Reads: open-tools/lint-kit (public, read-only).',
      'Agents push to: alice/lint-kit (your fork).',
      'Pull requests to open-tools/lint-kit come from you: the run ends with a one-click link, and you click Create on GitHub.',
    ])
  })

  it('finds the fork by its upstream\'s name too (its public connection made again)', async () => {
    renderConnections({}, [publicRead(), forkOf({ upstream: 'Open-Tools/Lint-Kit', upstream_connection: 'an-older-one' })])
    await cardOf()
    expect(statuses().map(([, status]) => status)).toStrictEqual(['Done', 'Done'])
  })

  it('asks nothing of the server until the licence is acknowledged', async () => {
    renderConnections({ [LIVE]: live('MIT'), [FORK]: () => links }, [publicRead()])
    const dialog = await openStep2()
    await userEvent.click(dialog.getByRole('button', { name: 'Continue' }))
    expect(dialog.getByText('Tick this to contribute under the repository\'s licence.')).toBeInTheDocument()
    expect(fetchApi.mock.calls.filter(([path]) => path.endsWith('/fork'))).toHaveLength(0)
  })

  it('sends the destination and the licence, then goes to the App\'s install page in this tab', async () => {
    const assign = stubLocationAssign('/agents/connections')
    renderConnections({ [LIVE]: live('MIT'), [FORK]: () => links }, [publicRead()])
    const dialog = await openStep2()
    await userEvent.click(dialog.getByLabelText('An organization I administer'))
    await userEvent.type(dialog.getByLabelText('Organization'), 'my-org')
    await userEvent.click(await dialog.findByLabelText('I have read the MIT licence and contribute under it'))
    await userEvent.click(dialog.getByRole('button', { name: 'Continue' }))
    await waitFor(() => { expect(assign).toHaveBeenCalledWith(links.install_url) })
    expect(sentFetchApiBody('/agents/engineering/connections/lint-kit/fork', 'POST'))
      .toStrictEqual({ account: 'organization', org: 'my-org', licence: 'MIT', app_id: '271828' })
  })

  it('says the server\'s refusal in its words (a licence changed, an opt-out)', async () => {
    renderConnections({ [LIVE]: live('MIT'),
      [FORK]: () => { throw new ApiError(409, 'open-tools/lint-kit opts out of bot pull requests (no-bot-prs)') } }, [publicRead()])
    const dialog = await openStep2()
    await userEvent.click(await dialog.findByLabelText('I have read the MIT licence and contribute under it'))
    await userEvent.click(dialog.getByRole('button', { name: 'Continue' }))
    expect(await dialog.findByRole('alert')).toHaveTextContent('opts out of bot pull requests')
  })

  it('offers the licence GitHub answers now, not the one stored at connect time, and sends it (7.58.01)', async () => {
    stubLocationAssign('/agents/connections')
    renderConnections({ [LIVE]: live('Apache-2.0'), [FORK]: () => links }, [publicRead()])
    const dialog = await openStep2()
    await userEvent.click(await dialog.findByLabelText('I have read the Apache-2.0 licence and contribute under it'))
    expect(dialog.queryByLabelText('I have read the MIT licence and contribute under it')).toBeNull()
    await userEvent.click(dialog.getByRole('button', { name: 'Continue' }))
    await waitFor(() => {
      expect(sentFetchApiBody('/agents/engineering/connections/lint-kit/fork', 'POST')).toMatchObject({ licence: 'Apache-2.0' })
    })
  })

  it.each([
    ['none now', live(null), /has no licence GitHub recognises now/],
    ['unreadable', () => { throw new ApiError(503, 'GitHub is busy') }, /could not be read on GitHub/],
  ])('offers nothing to tick and asks nothing of the server when the licence is %s', async (_case, answer, said) => {
    renderConnections({ [LIVE]: answer, [FORK]: () => links }, [publicRead()])
    const dialog = await openStep2()
    expect(await dialog.findByText(said)).toBeInTheDocument()
    expect(dialog.queryByRole('checkbox')).toBeNull()
    await userEvent.click(dialog.getByRole('button', { name: 'Continue' }))
    expect(fetchApi.mock.calls.filter(([path]) => path.endsWith('/fork'))).toHaveLength(0)
  })
})

describe('a fork connection', () => {
  const UPSTREAM = 'PUT /agents/engineering/connections/lint-kit-fork/upstream'

  /** The owner's fork listed with `routes`, its "Acknowledge the current licence…" pressed: the row. */
  async function acknowledgeOpened(routes: Record<string, RouteHandler>) {
    renderConnections(routes, [forkOf()])
    const row = within(await screen.findByTestId('connection-row-lint-kit-fork'))
    await userEvent.click(row.getByRole('button', { name: 'Acknowledge the current licence…' }))
    return row
  }

  it('says its upstream, its owner, the licence and its runs\' outcome, and has no edit in its menu', async () => {
    renderConnections({}, [forkOf()])
    const row = within(await screen.findByTestId('connection-row-lint-kit-fork'))
    expect([row.getByText('Fork of open-tools/lint-kit'), row.getByText(/Owner: alice/), row.getByText(/Licence acknowledged: MIT/),
      row.getByText(/one click away: alice clicks Create on GitHub\. Only the upstream's maintainers merge it\./)])
      .toHaveLength(4)
    await userEvent.click(row.getByRole('button', { name: 'Actions for alice/lint-kit' }))
    expect(screen.getAllByRole('menuitem').map((item) => item.textContent)).not.toContain('Change default branch…')
  })

  it('lets its owner acknowledge the upstream\'s licence as it is now, read live, once ticked (7.58.00)', async () => {
    const row = await acknowledgeOpened({ [LIVE]: live('Apache-2.0'), [UPSTREAM]: () => ({ connection: forkOf({ licence: 'Apache-2.0' }) }) })
    expect(await row.findByText('open-tools/lint-kit\'s licence now: Apache-2.0.')).toBeInTheDocument()
    const confirm = row.getByRole('button', { name: 'Acknowledge Apache-2.0' })
    expect(confirm).toBeDisabled()
    await userEvent.click(row.getByLabelText('I have read the Apache-2.0 licence and contribute under it'))
    await userEvent.click(confirm)
    await waitFor(() => {
      expect(sentFetchApiBody('/agents/engineering/connections/lint-kit-fork/upstream', 'PUT')).toStrictEqual({ licence: 'Apache-2.0' })
    })
    expect(await row.findByText(/Licence acknowledged: Apache-2\.0/)).toBeInTheDocument()
  })

  it('says the licence is unchanged, none, or unreadable, and the server\'s refusal in its words', async () => {
    const row = await acknowledgeOpened({ [LIVE]: live('MIT'), [UPSTREAM]: () => { throw new ApiError(409, 'open-tools/lint-kit\'s licence is GPL-3.0, not the MIT acknowledged') } })
    expect(await row.findByText(/It is the one you acknowledged\./)).toBeInTheDocument()
    await userEvent.click(row.getByLabelText('I have read the MIT licence and contribute under it'))
    await userEvent.click(row.getByRole('button', { name: 'Acknowledge MIT' }))
    expect(await row.findByRole('alert')).toHaveTextContent('licence is GPL-3.0, not the MIT acknowledged')
  })

  it('says an upstream with no licence takes no contribution, and offers nothing to tick', async () => {
    const row = await acknowledgeOpened({ [LIVE]: live(null) })
    expect(await row.findByText(/has no licence GitHub recognises now/)).toBeInTheDocument()
    expect(row.queryByRole('checkbox')).toBeNull()
  })

  it('says a licence that cannot be read on GitHub to try again', async () => {
    const row = await acknowledgeOpened({ [LIVE]: () => { throw new ApiError(503, 'GitHub is busy') } })
    expect(await row.findByRole('alert')).toHaveTextContent('could not be read on GitHub')
  })

  it('shows anyone but its owner why they cannot acknowledge it, and no control', async () => {
    renderConnections({}, [forkOf({ owned_by_me: false })])
    const row = within(await screen.findByTestId('connection-row-lint-kit-fork'))
    expect(row.getByText('Only alice, the connection\'s owner, can acknowledge the upstream\'s licence again.')).toBeInTheDocument()
    expect(row.queryByRole('button', { name: 'Acknowledge the current licence…' })).toBeNull()
  })
})
