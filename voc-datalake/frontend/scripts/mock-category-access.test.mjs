#!/usr/bin/env node

/**
 * The dev mock's category-access route inside a workspace (7.456.00's routes, as api/users_handler.py serves them;
 * 7.458.00's Members editor reads and writes them): with X-Workspace-Id, that workspace's own row, set by its admins
 * only (403 for an editor), for one of its members only (the one 404 for anyone else), the person named by a
 * member's sub (the Members page's) or by email; the deployment's row (no header) is another row and never changes.
 *
 * Run: node --test scripts/mock-category-access.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, describe, it } from 'node:test'
import { enableWorkspacesAndFind, mockCaller, useMockServer, workspaceCaller } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const inWorkspace = workspaceCaller(mock)

const VIC_BY_SUB = '/users/sub-viewer-demo/category-access'
const VIC_BY_EMAIL = '/users/viewer%40example.com/category-access'

describe('mock category access in a workspace: its own row, its admins, its members', () => {
  let acme = ''
  let juniper = ''

  before(async () => {
    acme = await enableWorkspacesAndFind(call)
    juniper = await enableWorkspacesAndFind(call, 'juniper')
  })
  after(async () => {
    await call('PUT', '/__mock/workspaces', { enabled: false })
  })

  it("sets a member's row in the workspace, named by sub, and reads it back there (by email too: one row)", async () => {
    const [status, saved] = await inWorkspace(acme, 'PUT', VIC_BY_SUB, { categories: ['delivery'], sources: null })
    assert.equal(status, 200, JSON.stringify(saved))
    assert.deepEqual([saved.all, saved.categories], [false, ['delivery']])
    for (const path of [VIC_BY_SUB, VIC_BY_EMAIL]) {
      const [, read] = await inWorkspace(acme, 'GET', path)
      assert.deepEqual([read.all, read.categories], [false, ['delivery']], path)
    }
  })

  it("leaves the deployment's row alone (no header: every category, as before)", async () => {
    const [status, read] = await call('GET', '/users/viewer-demo/category-access')
    assert.equal(status, 200)
    assert.equal(read.all, true)
  })

  it("refuses an editor of the workspace (juniper: the caller is its editor)", async () => {
    const [status] = await inWorkspace(juniper, 'PUT', '/users/editor%40example.com/category-access', { categories: ['*'] })
    assert.equal(status, 403)
  })

  it('answers the one 404 for a person who is not a member of the workspace', async () => {
    // Eddie (editor-demo) is juniper's admin, not one of acme's members.
    const [status] = await inWorkspace(acme, 'GET', '/users/editor%40example.com/category-access')
    assert.equal(status, 404)
  })
})
