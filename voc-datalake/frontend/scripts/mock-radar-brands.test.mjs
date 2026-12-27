#!/usr/bin/env node

/**
 * The dev mock's workspace Radar brand list against api/radar_handler.py `_refuse_dropping_named_brands`: inside a
 * workspace a list save is refused (409, naming the brand keys and the sources) while one of that workspace's own
 * saved scrapers or app connectors names a key the list does not hold; a source saved deployment-wide never counts
 * there, as the API reads each workspace's own config rows. The mock keeps one list of
 * sources for every scope and records each one's scope at its save (mock-radar-brands.js `noteSourceScope`).
 *
 * Run: node --test scripts/mock-radar-brands.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, describe, it } from 'node:test'
import { noteSourceScope, sourceScopeOf } from '../mock-radar-brands.js'
import { enableWorkspacesAndFind, mockCaller, useMockServer, workspaceCaller } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const inWorkspace = workspaceCaller(mock)

const RIVAL = { label: 'Rival Co.', domains: ['rival.example'] }
const OTHER = { label: 'Other Co.', domains: [] }
// A new scraper's save names its mode (G158: POST /scrapers refuses a body without one, 400).
const scraper = (id, brand) => ({ mode: 'create', scraper: { id, name: id, base_url: 'https://rival.example/reviews', frequency_minutes: 0, radar_brand: brand } })

describe('mock source scopes: keyed by plugin and id', () => {
  it('reads a scope by plugin and id alone, one per plugin, the latest save winning', () => {
    noteSourceScope('webscraper', 'scope-key', { headers: { 'x-workspace-id': 'ws_acme' } })
    // The key is the source's plugin and id, so any object stored under that id (a copy included) reads it.
    assert.equal(sourceScopeOf('webscraper', 'scope-key'), 'ws_acme')
    assert.equal(sourceScopeOf('app_reviews_ios', 'scope-key'), null)
    noteSourceScope('webscraper', 'scope-key', { headers: {} })
    assert.equal(sourceScopeOf('webscraper', 'scope-key'), null)
  })
})

describe('mock Radar brand list in a workspace: a brand its own sources name stays', () => {
  let acme = ''

  before(async () => {
    acme = await enableWorkspacesAndFind(call)
    assert.equal((await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [RIVAL] }))[0], 200)
  })
  after(async () => {
    await inWorkspace(acme, 'DELETE', '/scrapers/acme-rival')
    await call('DELETE', '/scrapers/deployment-rival')
    await call('PUT', '/__mock/workspaces', { enabled: false })
  })

  // The three run in order (node:test runs a describe's tests in turn): the first saves acme-rival, the second
  // deletes it. A source saved in a second workspace is not tested: the mock's other workspace (juniper) makes the
  // caller an editor, who can set no list there, so no source can name a brand in it.
  it('refuses a save without a key an acme scraper names, naming the key and the scraper', async () => {
    assert.equal((await inWorkspace(acme, 'POST', '/scrapers', scraper('acme-rival', 'rival-co')))[0], 200)
    const [status, body] = await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [OTHER] })
    assert.equal(status, 409)
    assert.equal(body.error, 'These sources name a Radar brand this list does not hold (rival-co): acme-rival (webscraper). '
      + 'Remove the Radar brand from each of them first, or keep the brand in the list (renaming a brand changes its key).')
    assert.deepEqual((await inWorkspace(acme, 'GET', '/radar/brands'))[1].brands.map((brand) => brand.key), ['rival-co'])
    // A list that keeps the named key is saved (red while `kept` read a key stored brands do not have).
    const [kept, keptBody] = await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [RIVAL, OTHER] })
    assert.equal(kept, 200, JSON.stringify(keptBody))
  })

  it('never counts a source saved deployment-wide, even one naming the very key acme drops', async () => {
    // Acme's own scraper gone, only a deployment-wide one names rival-co: acme's list may drop it (the API reads only
    // acme's config rows). Red if the mock judged every scope's sources.
    assert.equal((await inWorkspace(acme, 'DELETE', '/scrapers/acme-rival'))[0], 200)
    assert.equal((await call('POST', '/scrapers', scraper('deployment-rival', 'rival-co')))[0], 200)
    const [status, body] = await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [] })
    assert.equal(status, 200, JSON.stringify(body))
    assert.equal((await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [RIVAL] }))[0], 200)
  })

  it('names an app connector saved in acme too, and lets the brand go once no acme source names it', async () => {
    const app = { mode: 'create', app: { app_name: 'Rival app', app_id: '555000124', radar_brand: 'rival-co' } }
    const [saved, body] = await inWorkspace(acme, 'POST', '/integrations/app_reviews_ios/apps', app)
    assert.equal(saved, 200)
    const [status, refused] = await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [] })
    assert.equal(status, 409)
    assert.match(refused.error, /\(rival-co\): Rival app \(app_reviews_ios\)\. /)
    await inWorkspace(acme, 'DELETE', `/integrations/app_reviews_ios/apps/${encodeURIComponent(body.app.id)}`)
    assert.equal((await inWorkspace(acme, 'PUT', '/radar/brands', { brands: [] }))[0], 200)
  })
})
