/**
 * @fileoverview The Knowledge review's document switcher shows which document is on screen: the pressed segment
 * (`aria-pressed`) is the shown document's, never another's, and each package's switcher is its own (7.210.00's check
 * of a screenshot where Architecture looked pressed while Conventions showed).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { BASE, version } from '@test/knowledgeReviewFixtures'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { KnowledgeReview } = await import('./KnowledgeReview')

const PACKAGES = [
  { package: '.', segment: '=2E', approved_version: 1, versions: [version('.', 1, 'approved'), version('.', 2, 'draft')] },
  { package: 'packages/web', segment: 'packages=2Fweb', approved_version: null, versions: [version('packages/web', 1, 'draft')] },
]
const documents = (pkg: string, number: number) => ({ connection: 'storefront', version: version(pkg, number, 'draft'),
  documents: { architecture: `# Architecture of ${pkg}\n\nThe API lives in src/api.\n`,
    convention: `# Conventions of ${pkg}\n\nErrors are typed results.\n` } })

function renderReview() {
  routeFetchApi({
    [`GET ${BASE}`]: () => ({ connection: 'storefront', rendering: null, packages: PACKAGES }),
    [`GET ${BASE}/%3D2E/versions/1`]: () => documents('.', 1),
    [`GET ${BASE}/%3D2E/versions/2`]: () => documents('.', 2),
    [`GET ${BASE}/packages%3D2Fweb/versions/1`]: () => documents('packages/web', 1),
  }, { missStatus: 500 })
  renderWithQueryClient(<TestRouter><KnowledgeReview connection="storefront" /></TestRouter>)
}

/** A package's card: the section its heading names. */
async function card(name: string): Promise<HTMLElement> {
  const section = (await screen.findByRole('heading', { level: 3, name })).closest('section')
  if (section === null) throw new Error(`no card for ${name}`)
  return section
}

/** The repository's card, in Read view, with Conventions chosen; its switcher. */
async function conventionsChosen() {
  renderReview()
  const repository = within(await card('The repository'))
  await userEvent.click(repository.getByRole('button', { name: 'Read' }))
  const switcher = within(repository.getByRole('group', { name: 'Document' }))
  await userEvent.click(switcher.getByRole('button', { name: 'Conventions' }))
  return { repository, switcher }
}

beforeEach(() => { resetFetchApi() })

describe('Knowledge review: the document switcher', () => {
  it('presses the shown document\'s segment', async () => {
    const { repository, switcher } = await conventionsChosen()
    expect(await repository.findByRole('heading', { level: 1, name: 'Conventions of .' })).toBeInTheDocument()
    expect(switcher.getByRole('button', { name: 'Conventions' })).toHaveAttribute('aria-pressed', 'true')
  })

  it('presses only it, never the document shown first', async () => {
    const { switcher } = await conventionsChosen()
    expect(switcher.getByRole('button', { name: 'Architecture' })).toHaveAttribute('aria-pressed', 'false')
    expect(switcher.getAllByRole('button').filter((button) => button.getAttribute('aria-pressed') === 'true')).toHaveLength(1)
  })

  it('keeps each package\'s switcher its own', async () => {
    renderReview()
    const repository = within(await card('The repository'))
    const web = within(await card('Package packages/web'))
    const repositorySwitcher = within(repository.getByRole('group', { name: 'Document' }))
    await userEvent.click(repositorySwitcher.getByRole('button', { name: 'Conventions' }))
    // (the click took effect in its own card, so the other card's Architecture below is not pressed by default only)
    expect(repositorySwitcher.getByRole('button', { name: 'Conventions' })).toHaveAttribute('aria-pressed', 'true')
    expect(within(web.getByRole('group', { name: 'Document' })).getByRole('button', { name: 'Architecture' }))
      .toHaveAttribute('aria-pressed', 'true')
    expect(await web.findByRole('heading', { level: 1, name: 'Architecture of packages/web' })).toBeInTheDocument()
  })
})
