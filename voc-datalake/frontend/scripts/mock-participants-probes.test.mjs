#!/usr/bin/env node

/**
 * The dev mock answers an add as the API does (the email probes, shared/participants_routes.py): its non-admin app
 * user (`x-mock-board-viewer: user`) is told how many went ahead and what was refused, the same for a known address
 * and a new one, never who was already a person or already on the list; its admin keeps added / already / created
 * and the project's view. Boots mock-server.js, which picks its own port.
 *
 * Run: node --test scripts/mock-participants-probes.test.mjs
 */

import { strict as assert } from 'node:assert'
import { describe, it } from 'node:test'
import { useMockServer } from './mock-server-harness.mjs'

const mock = useMockServer()
const APP_USER = { 'x-mock-board-viewer': 'user' }

async function call(method, path, body, headers = {}) {
  const response = await fetch(`${mock.base}${path}`, {
    method, headers: { 'Content-Type': 'application/json', ...headers }, body: JSON.stringify(body),
  })
  return [response.status, await response.json()]
}

describe('dev mock: an add answers its caller as the API does', () => {
  it('tells the app user how many went ahead, a known address as a new one, and the admin who was there', async () => {
    const [, { list }] = await call('POST', '/participants/lists', { name: 'Probe panel', kind: 'paid' })
    const path = `/participants/lists/${list.list_id}/members`
    const [, first] = await call('POST', path, { people: [{ email: 'probe-known@example.com' }] })
    assert.deepEqual(first, { added: 1, already: 0, created: 1, rejected: [] })
    const [, known] = await call('POST', path, { people: [{ email: 'probe-known@example.com' }] }, APP_USER)
    const [, fresh] = await call('POST', path, { people: [{ email: 'probe-new@example.com' }] }, APP_USER)
    assert.deepEqual([known, fresh], [{ accepted: 1, rejected: [] }, { accepted: 1, rejected: [] }])
  })

  it('counts a repeated address once, and refuses a known external address as a new one', async () => {
    const [, { list }] = await call('POST', '/participants/lists', { name: 'Probe external', kind: 'paid' })
    const path = `/participants/lists/${list.list_id}/members`
    await call('POST', path, { people: [{ email: 'probe-outside@other.example' }] })
    const [, twice] = await call('POST', path, { people: [{ email: 'probe-twice@example.com' }, { email: 'probe-twice@example.com' }] }, APP_USER)
    assert.deepEqual(twice, { accepted: 1, rejected: [] })
    const [, { settings }] = await call('GET', '/participants/settings')
    await call('PUT', '/participants/settings', { company_domains: ['example.com'], allow_external_people: false })
    try {
      const [, known] = await call('POST', path, { people: [{ email: 'probe-outside@other.example' }] }, APP_USER)
      const [, fresh] = await call('POST', path, { people: [{ email: 'probe-new-outside@other.example' }] }, APP_USER)
      assert.deepEqual([known.accepted, known.rejected[0]?.reason], [0, 'external_not_allowed'])
      assert.deepEqual([fresh.accepted, fresh.rejected[0]?.reason], [0, 'external_not_allowed'])
    } finally {
      await call('PUT', '/participants/settings', {
        company_domains: settings.company_domains, allow_external_people: settings.allow_external_people,
      })
    }
  })

  it("tells the app user how many it linked to a project, never the project's people", async () => {
    const path = '/participants/projects/proj-probe'
    const [status, answer] = await call('POST', path, { people: [{ email: 'probe-link@example.com' }] }, APP_USER)
    assert.deepEqual([status, answer], [200, { accepted: 1, rejected: [] }])
    const [, admin] = await call('POST', path, { people: [{ email: 'probe-link-2@example.com' }] })
    assert.equal(admin.created, 1)
    assert.deepEqual(admin.people.map((person) => person.email).sort(), ['probe-link-2@example.com', 'probe-link@example.com'])
  })
})
