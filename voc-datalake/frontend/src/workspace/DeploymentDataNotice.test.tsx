/**
 * The note on the pages that show or write the deployment's data while another workspace is picked: shown when the
 * server says the current workspace still shares the deployment's data (`deployment_shared`, every workspace but
 * default until the flip), and on none otherwise: not in default, not after the flip, not outside a workspace, not
 * from a server that does not say, and not for an answer about another workspace. The pages that carry it are listed
 * below (a source check: ProjectDetail's focus view and the e2e render it). With the projects' switch on
 * (`projects_shared: false`), the note names no projects, and the pages that show the projects' scope alone carry none.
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

const NO_PROJECTS_TEXT = 'People, agents, company settings and the home brief are shared across the deployment until '
  + `workspaces are switched on: what you see and create here does not belong to ${ACME.name} alone.`
const TEXT = /Projects, people, agents, company settings and the home brief are shared across the deployment until workspaces are switched on/

function renderNotice(workspace: Record<string, unknown>, projects = false): QueryClient {
  routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace: { platform_admin: false, trial: null, playbook: null, ...workspace } }) })
  const client = createTestQueryClient()
  render(<QueryClientProvider client={client}><DeploymentDataNotice projects={projects} /></QueryClientProvider>)
  return client
}

/** Resolves once the server's answer about the current workspace has been read. */
async function answered(client: QueryClient): Promise<void> {
  await waitFor(() => { expect(client.getQueryState(currentWorkspaceKey(ACME.id))?.status).toBe('success') })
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
    await answered(client)
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it('shows nothing outside a workspace', () => {
    setCurrentWorkspace(null)
    renderNotice({ ...ACME, deployment_shared: true })
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  // 7.614.00 (b-, the Mac VoC's pass): with the projects' switch on, the projects are the workspace's own.
  it('names no projects once the projects are the workspace\'s own, the rest still shared', async () => {
    renderNotice({ ...ACME, deployment_shared: true, projects_shared: false })
    const note = await screen.findByRole('note')
    expect(note).toHaveTextContent(NO_PROJECTS_TEXT)
    expect(note.textContent).not.toMatch(/project/i)
  })

  it('shows nothing on a projects page once the projects are the workspace\'s own', async () => {
    const client = renderNotice({ ...ACME, deployment_shared: true, projects_shared: false }, true)
    await answered(client)
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it.each([
    ['the projects shared too', { projects_shared: true }],
    ['a server that does not say', {}],
  ])('still shows the whole note on a projects page with %s', async (_case, projects) => {
    renderNotice({ ...ACME, deployment_shared: true, ...projects }, true)
    expect(await screen.findByRole('note')).toHaveTextContent(TEXT)
  })
})

describe('the projects\' own pages say so', () => {
  // Prioritization's rows, ballots and scoring are the board of the request's projects scope (projects_handler.py).
  const pages = ['Projects/Projects.tsx', 'ProjectDetail/ProjectDetail.tsx', 'Prioritization/Prioritization.tsx']
  it.each(pages)('%s', (page) => {
    const source = readFileSync(join(__dirname, '..', 'pages', page), 'utf8')
    expect(source).toMatch(/<DeploymentDataNotice projects \/>/)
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
