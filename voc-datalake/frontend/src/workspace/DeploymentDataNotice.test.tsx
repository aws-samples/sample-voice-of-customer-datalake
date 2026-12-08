/**
 * The note on the pages that show or write the deployment's data while another workspace is picked: shown when the
 * server says the current workspace still shares the deployment's data (`deployment_shared`, every workspace but
 * default until the flip), and on none otherwise: not in default, not after the flip, not outside a workspace, not
 * from a server that does not say, and not for an answer about another workspace. The pages that carry it are listed
 * below (a source check: ProjectDetail's focus view and the e2e render it).
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query'
import { createTestQueryClient } from '../test/query-client'

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ACME } from '../test/workspaceFixtures'
import { currentWorkspaceKey } from '../api/workspacesApi'
import { setCurrentWorkspace } from './currentWorkspace'
import DeploymentDataNotice from './DeploymentDataNotice'

const TEXT = /Projects, people, agents, company settings and the home brief are shared across the deployment until workspaces are switched on/

function renderNotice(workspace: Record<string, unknown>): QueryClient {
  routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace: { platform_admin: false, trial: null, playbook: null, ...workspace } }) })
  const client = createTestQueryClient()
  render(<QueryClientProvider client={client}><DeploymentDataNotice /></QueryClientProvider>)
  return client
}

beforeEach(() => { resetFetchApi(); setCurrentWorkspace(ACME) })
afterEach(() => { setCurrentWorkspace(null) })

describe('DeploymentDataNotice', () => {
  it("says, by the workspace's name, that what is seen and created here is the deployment's", async () => {
    renderNotice({ ...ACME, deployment_shared: true })
    const note = await screen.findByRole('note')
    expect(note).toHaveTextContent(TEXT)
    expect(note).toHaveTextContent(`does not belong to ${ACME.name} alone.`)
  })

  it.each([
    ['default, or any workspace after the flip', { ...ACME, deployment_shared: false }],
    ['a server that does not say', { ...ACME }],
    ['an answer about another workspace', { ...ACME, id: 'ws_01JCJNPR0000000000000000J1', deployment_shared: true }],
  ])('shows nothing for %s', async (_case, workspace) => {
    const client = renderNotice(workspace)
    // The answer has been read, and still nothing.
    await waitFor(() => { expect(client.getQueryState(currentWorkspaceKey(ACME.id))?.status).toBe('success') })
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it('shows nothing outside a workspace', () => {
    setCurrentWorkspace(null)
    renderNotice({ ...ACME, deployment_shared: true })
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })
})

describe('the pages that show or write the deployment’s data carry the note', () => {
  // Room votes render inside Prioritization and Plans inside Agents (PRFAQRow.tsx, Agents.tsx), so those pages' note
  // covers them; the public vote page (/vote) is outside any workspace. The feedback boards are a workspace's own
  // (7.455.00): their pages carry no note, and their Insights tab says it is not available in a workspace yet.
  it.each([
    'Projects/Projects.tsx', 'ProjectDetail/ProjectDetail.tsx', 'Prioritization/Prioritization.tsx',
    'Participants/Participants.tsx', 'Company/Company.tsx', 'Home/Home.tsx',
    'Agents/Agents.tsx', 'Connect/Connect.tsx',
  ])('%s', (page) => {
    const source = readFileSync(join(__dirname, '..', 'pages', page), 'utf8')
    expect(source).toContain("import DeploymentDataNotice from '../../workspace/DeploymentDataNotice'")
    expect(source).toMatch(/<DeploymentDataNotice[ />]/)
  })
})
