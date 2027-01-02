/**
 * The caller's workspaces client: the wire paths of workspaces_handler.py and the lenient read (a row this
 * build cannot read is left out; an unreadable answer is no workspace).
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { readMyWorkspaces, workspacesApi } from './workspacesApi'
import { ACME, JUNIPER } from '../test/workspaceFixtures'
import { engineeringCallScope } from '../workspace/workspacesRequired'

beforeEach(() => resetFetchApi())

describe('readMyWorkspaces', () => {
  it('keeps the readable rows in the server\'s order', () => {
    const juniper = { ...JUNIPER, role: 'viewer' }
    expect(readMyWorkspaces({ workspaces: [ACME, juniper] })).toStrictEqual([ACME, juniper])
  })

  it('leaves out a row with an unknown role, a slug that cannot be a base path or a missing field', () => {
    const rows = [{ ...ACME, role: 'owner' }, { ...ACME, slug: 'Bad Slug' }, { ...ACME, slug: 'admin' }, { name: 'x' }, 'junk', ACME]
    expect(readMyWorkspaces({ workspaces: rows })).toStrictEqual([ACME])
  })

  it.each([[null], [{}], [{ workspaces: 'none' }], ['nope']])('reads %j as no workspace', (raw) => {
    expect(readMyWorkspaces(raw)).toStrictEqual([])
  })
})

describe('workspacesApi', () => {
  it('lists GET /me/workspaces', async () => {
    routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME] }) })
    await expect(workspacesApi.list()).resolves.toStrictEqual([ACME])
  })

  // 8.00.00 (W4): every workspace has its own engineering agents, so their calls name the current workspace whatever
  // the API says of the deployment's engineering scope (api/client.ts).
  it.each([[{ engineering_workspace: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9' }], [{}], [{ engineering_workspace: 7 }]])(
    "reads %j and keeps the engineering agents' calls on the current workspace", async (extra) => {
      routeFetchApi({ 'GET /me/workspaces': () => ({ workspaces: [ACME], ...extra }) })
      await workspacesApi.list()
      expect(engineeringCallScope()).toBe('workspace')
    })

  /** `GET /me/workspaces/current` as read when the server answers `workspace`. */
  function currentAnswering(workspace: Record<string, unknown>) {
    routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace }) })
    return workspacesApi.current()
  }
  /** What a workspace with no trial, no playbook and its own projects reads as. */
  const UNSET = { trial: null, playbook: null, projects_shared: false }

  it('reads GET /me/workspaces/current as the workspace, without platform_admin', async () => {
    await expect(currentAnswering({ ...ACME, platform_admin: true })).resolves.toStrictEqual({ ...ACME, ...UNSET })
  })

  it('reads whether the workspace still shows the deployment’s projects, and anything else as no', async () => {
    await expect(currentAnswering({ ...ACME, projects_shared: true })).resolves.toMatchObject({ projects_shared: true })
    await expect(currentAnswering({ ...ACME, projects_shared: 'yes' })).resolves.toMatchObject({ projects_shared: false })
  })

  it('no longer reads deployment_shared (8.00.00: every workspace holds its own people, agents and brief)', async () => {
    const read = await currentAnswering({ ...ACME, deployment_shared: true })
    expect(Object.keys(read)).not.toContain('deployment_shared')
  })

  // 7.71.00: a trial workspace's state and the playbook suggested to the caller, read leniently.
  it('reads its trial and the suggested playbook, and reads anything else as none', async () => {
    const trial = { days: 14, expires_at: '2026-12-05T09:00:00+00:00', paused_at: null, converted_at: null, paused: null }
    await expect(currentAnswering({ ...ACME, trial, playbook: 'qa' }))
      .resolves.toStrictEqual({ ...ACME, trial, playbook: 'qa', projects_shared: false })
    await expect(currentAnswering({ ...ACME, trial: 'soon', playbook: 'ceo' })).resolves.toStrictEqual({ ...ACME, ...UNSET })
  })

  it('rejects with the API\'s 404 for a workspace the caller cannot enter', async () => {
    routeFetchApi({})
    await expect(workspacesApi.current()).rejects.toThrow('404')
  })
})
