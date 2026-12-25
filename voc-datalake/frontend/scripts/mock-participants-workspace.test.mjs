#!/usr/bin/env node

/**
 * The dev mock's participants per workspace (mock-participants.js, as lambda/shared/participants_access.py answers,
 * 8.00.00): a list made in acme is acme's alone, never the deployment's; the deployment's fixtures stay with no header;
 * a workspace's settings are its own; an editor of a workspace (juniper) is refused with the server's sentence; a
 * workspace the caller is no member of is the one 404.
 *
 * Boots mock-server.js on a free port. Run: node --test scripts/mock-participants-workspace.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, describe, it } from 'node:test'
import { enableWorkspacesAndFind, mockCaller, useMockServer, workspaceCaller } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const inWorkspace = workspaceCaller(mock)
const NAME = 'Acme trail testers'

const listNames = ([, body]) => body.lists.map((row) => row.name)

describe("the mock's participants in a workspace", () => {
  let acme = ''
  let juniper = ''
  before(async () => {
    acme = await enableWorkspacesAndFind(call)
    juniper = await enableWorkspacesAndFind(call, 'juniper')
  })
  after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

  it("keeps a list made in acme to acme, the deployment's lists untouched", async () => {
    const before = listNames(await inWorkspace(undefined, 'GET', '/participants/lists'))
    const [status] = await inWorkspace(acme, 'POST', '/participants/lists', { name: NAME, kind: 'beta' })
    assert.equal(status, 201)
    assert.deepEqual(listNames(await inWorkspace(acme, 'GET', '/participants/lists')), [NAME])
    assert.deepEqual(listNames(await inWorkspace(undefined, 'GET', '/participants/lists')), before)
    assert.ok(!before.includes(NAME))
  })

  it("saves a workspace's settings on its own row, the deployment's unchanged", async () => {
    const [, deployment] = await inWorkspace(undefined, 'GET', '/participants/settings')
    const [status] = await inWorkspace(acme, 'PUT', '/participants/settings', { sender_name: 'Acme Outfitters' })
    assert.equal(status, 200)
    const [, own] = await inWorkspace(acme, 'GET', '/participants/settings')
    assert.equal(own.settings.sender_name, 'Acme Outfitters')
    const [, again] = await inWorkspace(undefined, 'GET', '/participants/settings')
    assert.deepEqual(again.settings, deployment.settings)
  })

  it("refuses a workspace's editor with the server's sentence", async () => {
    const [status, body] = await inWorkspace(juniper, 'GET', '/participants/lists')
    assert.equal(status, 403)
    assert.equal(body.error, "A workspace's participants are its admins' to see and change: ask an admin of this workspace.")
  })

  it('answers the one 404 for a workspace that is not there', async () => {
    const [status] = await inWorkspace('ws_01JCNONE0000000000000000N1', 'GET', '/participants/lists')
    assert.equal(status, 404)
  })
})
