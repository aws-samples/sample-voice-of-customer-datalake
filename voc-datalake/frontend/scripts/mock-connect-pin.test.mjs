#!/usr/bin/env node

/**
 * The dev mock's pin of a credential made inside a workspace (3h-S9) against the server's `require_pin`
 * (lambda/shared/mcp_workspace_pin.py): the four outcomes both are held to come from one fixture table,
 * lambda/shared/test/fixtures/mcp-pin-outcomes.json, which test_mcp_credential_pin.py reads for the server. A project
 * of the workspace mints; a project of another workspace the caller is in, and a deployment project, are the named
 * 400 (`PIN_ELSEWHERE`'s text, read here from the Python source, and its code); a project that does not exist is the
 * pin's 404 (`pin_not_found`). A platform admin is never let in where they are not a member (`pinned_context`: 403 `NOT_A_MEMBER`).
 * With no X-Workspace-Id the mint is the deployment's, as before.
 *
 * Run: node --test scripts/mock-connect-pin.test.mjs
 */

import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { after, before, describe, it } from 'node:test'
import { ACME_PROJECT_ID, JUNIPER_PROJECT_ID } from '../mock-workspaces.js'
import { NOT_A_MEMBER, PIN_ELSEWHERE } from '../mock-connect.js'
import { mockCaller, useMockServer } from './mock-server-harness.mjs'

const SHARED = new URL('../../lambda/shared/', import.meta.url)
const { outcomes } = JSON.parse(readFileSync(new URL('test/fixtures/mcp-pin-outcomes.json', SHARED), 'utf8'))

/** `PIN_ELSEWHERE`'s text as the Python source writes it (one string, or adjacent literals in parentheses). */
function pythonConstant(name) {
  const source = readFileSync(new URL('mcp_workspace_pin.py', SHARED), 'utf8')
  const match = source.match(new RegExp(`^${name}: Final = (\\([^)]*\\)|'[^'\\n]*'|"[^"\\n]*")`, 'm'))
  assert.ok(match, `${name} not found in mcp_workspace_pin.py`)
  return [...match[1].matchAll(/'([^'\n]*)'|"([^"\n]*)"/g)].map((part) => part[1] ?? part[2]).join('')
}

// (the caller is acme's admin and juniper's editor: a member of the workspace and of one other, as the table says)
const PIN_OF = { own: ACME_PROJECT_ID, other: JUNIPER_PROJECT_ID, deployment: 'proj_1', missing: 'proj_does_not_exist' }
const mock = useMockServer()
const call = mockCaller(mock)

async function mintIn(workspaceId, projectId) {
  const headers = { 'Content-Type': 'application/json', ...(workspaceId === undefined ? {} : { 'X-Workspace-Id': workspaceId }) }
  const body = { name: 'Pinned laptop', scope: 'read', project_id: projectId }
  const response = await fetch(`${mock.base}/connect/tokens`, { method: 'POST', headers, body: JSON.stringify(body) })
  return [response.status, await response.json()]
}

describe('mock credential pin inside a workspace', () => {
  let acmeId = ''
  let juniperId = ''
  before(async () => {
    // (the flip modelled: the rule takes effect with it, as test_mcp_credential_pin.py turns RESOLVE on)
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, resolve: true }))[0], 200)
    const [, { workspaces }] = await call('GET', '/me/workspaces')
    acmeId = workspaces.find((workspace) => workspace.slug === 'acme').id
    juniperId = workspaces.find((workspace) => workspace.slug === 'juniper').id
  })
  after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

  it('copies the server refusal texts word for word', () => {
    assert.equal(PIN_ELSEWHERE, pythonConstant('PIN_ELSEWHERE'))
    assert.equal(NOT_A_MEMBER, pythonConstant('NOT_A_MEMBER'))
  })

  it('names every pin the fixture table has', () => {
    assert.deepEqual(outcomes.map((outcome) => outcome.pin).sort(), Object.keys(PIN_OF).sort())
  })

  for (const outcome of outcomes) {
    it(`answers ${outcome.case} as the server does (${outcome.status})`, async () => {
      const [status, body] = await mintIn(acmeId, PIN_OF[outcome.pin])
      assert.equal(status, outcome.status)
      if (outcome.status === 200) {
        assert.equal(body.project_id, PIN_OF[outcome.pin])
        assert.equal(body.workspace_id, acmeId)
        assert.match(body.token, /^voc_tok_/)
        return
      }
      assert.equal(body.code, outcome.code)
      assert.equal(body.error, outcome.error_constant === undefined ? outcome.error : pythonConstant(outcome.error_constant))
    })
  }

  it('lists only the workspace\'s own projects inside it, the deployment\'s without the header', async () => {
    const listed = async (workspaceId) => {
      const headers = workspaceId === undefined ? {} : { 'X-Workspace-Id': workspaceId }
      const response = await fetch(`${mock.base}/projects`, { headers })
      return (await response.json()).projects.map((project) => project.project_id)
    }
    assert.deepEqual(await listed(acmeId), [ACME_PROJECT_ID])
    const deployment = await listed(undefined)
    assert.ok(deployment.includes('proj_1') && !deployment.includes(ACME_PROJECT_ID))
  })

  it('mints a deployment project with no workspace named, as before; a missing one is the pin\'s 404', async () => {
    const [status, body] = await mintIn(undefined, 'proj_1')
    assert.equal(status, 200)
    assert.equal(body.project_id, 'proj_1')
    assert.equal(body.workspace_id, null)
    assert.deepEqual(await mintIn(undefined, 'proj_does_not_exist'),
      [404, { success: false, error: 'Project not found', code: 'pin_not_found' }])
  })

  it('checks the name, scope and lifetime before the pin, in the server\'s order', async () => {
    const response = await fetch(`${mock.base}/connect/tokens`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Workspace-Id': acmeId },
      body: JSON.stringify({ name: ' ', scope: 'read', project_id: 'proj_does_not_exist' }),
    })
    assert.deepEqual([response.status, await response.json()], [400, { success: false, error: 'name is required' }])
  })

  it('refuses a platform admin a workspace id that names none, as pinned_context does (403), before any pin', async () => {
    assert.deepEqual(await mintIn('ws_01JNOTMINE00000000000000A1', 'proj_1'), [403, { success: false, error: NOT_A_MEMBER }])
  })

  // (last: the caller leaves juniper, which the switch's next turn-on restores)
  it('once the caller has left juniper: no credential there as a platform admin, and its project is the one 404', async () => {
    const [left] = await fetch(`${mock.base}/me/workspaces/current/members/sub-admin-demo`, {
      method: 'DELETE', headers: { 'X-Workspace-Id': juniperId },
    }).then(async (response) => [response.status, await response.json()])
    assert.equal(left, 200)
    assert.deepEqual(await mintIn(juniperId, undefined), [403, { success: false, error: NOT_A_MEMBER }])
    assert.deepEqual(await mintIn(acmeId, JUNIPER_PROJECT_ID),
      [404, { success: false, error: 'Project not found', code: 'pin_not_found' }])
  })
})

describe('mock credential pin inside a workspace, before the flip', () => {
  let acmeId = ''
  before(async () => {
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true }))[0], 200)
    const [, { workspaces }] = await call('GET', '/me/workspaces')
    acmeId = workspaces.find((workspace) => workspace.slug === 'acme').id
  })
  after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

  it('lists the deployment\'s projects inside a workspace, as the projects API does until the flip', async () => {
    const response = await fetch(`${mock.base}/projects`, { headers: { 'X-Workspace-Id': acmeId } })
    const listed = (await response.json()).projects.map((project) => project.project_id)
    assert.ok(listed.includes('proj_1') && !listed.includes(ACME_PROJECT_ID))
  })

  it('pins a deployment project inside a workspace, as before 3h-S9; a missing one is the pin\'s 404', async () => {
    const [status, body] = await mintIn(acmeId, 'proj_1')
    assert.equal(status, 200)
    assert.deepEqual([body.project_id, body.workspace_id], ['proj_1', acmeId])
    assert.deepEqual(await mintIn(acmeId, 'proj_does_not_exist'),
      [404, { success: false, error: 'Project not found', code: 'pin_not_found' }])
  })
})
