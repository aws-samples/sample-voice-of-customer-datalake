#!/usr/bin/env node

/**
 * The dev mock's workspaces against workspaces_handler: no workspace by default, two after the
 * `/__mock/workspaces` switch (admin of acme, editor of juniper), `/me/workspaces/current` honouring
 * X-Workspace-Id (400 without it, one 404 for any id that is not the caller's), the members routes with their
 * refusals (403 for a non-admin, 409 for the last admin or a person already a member, a leave), the platform list
 * and create (409 for a taken slug), and the platform-admin grant and revoke (users routes in mock-server.js). Also a
 * workspace's plugins and brand (mock-workspace-settings.js: every enable held with 409, a disable answered, the brand
 * per workspace for its admins) and the deployment's brand and default model without the header (mock-server.js).
 * The current workspace's rename (its admins; the name trimmed, 1 to 80 characters, no control character) and its
 * delete (mock-workspace-delete.js: the slug typed exactly, a legal basis, no export running; then the one 404).
 * A deployment born on workspaces (`required`, 7.309.00's first run): the list says so, the caller is in none, the
 * projects list and create naming none answer the 409, a workspace's own projects answer its members only (a platform
 * admin who is not one gets the one 404, as from the server's projects seam), `empty` and `platformAdmin: false`, and
 * the default once off.
 *
 * Run: node --test scripts/mock-workspaces.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, beforeEach, describe, it } from 'node:test'
import { mockCaller, useMockServer, workspaceCaller } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const CALLER = 'sub-admin-demo'

/** `[status, json]` of `method path` with X-Workspace-Id `id` (none when undefined). */
const inWorkspace = workspaceCaller(mock)

const current = (id) => inWorkspace(id, 'GET', '/me/workspaces/current')
/** The caller, a platform admin, enters the workspace as its admin. */
async function assertEntersAsAdmin(id) {
  const [status, body] = await current(id)
  assert.deepEqual([status, body.workspace.role, body.workspace.platform_admin], [200, 'admin', true])
}
const members = (id) => inWorkspace(id, 'GET', '/me/workspaces/current/members')
const member = (sub) => `/me/workspaces/current/members/${sub}`
const PLUGINS = '/me/workspaces/current/plugins'
const BRAND = '/settings/brand'
const EXPORT = '/me/workspaces/current/export'
const NOT_DOWNLOADABLE = 'No export can be downloaded: the newest is not completed, or its 7 days are over. Start a new export'
// (7.55.01: the workspace's form brand, `form_theme`, null until one is saved: settings_handler.py)
const EMPTY_BRAND = { brand_name: '', brand_handles: [], hashtags: [], urls_to_track: [], form_theme: null }

/** The mock's workspaces by slug, as `GET /me/workspaces` lists them. */
async function mine() {
  const [, { workspaces }] = await call('GET', '/me/workspaces')
  return Object.fromEntries(workspaces.map((workspace) => [workspace.slug, workspace]))
}

describe('mock workspaces', () => {
  it('lists no workspace by default, as a deployment before workspaces', async () => {
    assert.deepEqual(await call('GET', '/me/workspaces'), [200, { workspaces: [] }])
    assert.deepEqual(await call('GET', '/platform/workspaces'), [200, { workspaces: [], next_cursor: null }])
  })

  it('creates no workspace while the switch is off', async () => {
    const [status, body] = await call('POST', '/platform/workspaces', { name: 'Acme Outfitters', slug: 'acme' })
    assert.equal(status, 400)
    assert.match(body.error, /__mock\/workspaces/)
  })

  describe('with the switch on', () => {
    // Each switch starts afresh, so every test sees the two fixtures as they are.
    beforeEach(async () => { assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true }))[0], 200) })
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it('lists acme (admin) and juniper (editor) by name, with server-shaped ids', async () => {
      const [status, body] = await call('GET', '/me/workspaces')
      assert.equal(status, 200)
      assert.deepEqual(body.workspaces.map(({ name, slug, role }) => [name, slug, role]),
        [['Acme Outfitters', 'acme', 'admin'], ['Juniper Trail Co.', 'juniper', 'editor']])
      assert.ok(body.workspaces.every(({ id }) => /^ws_[0-7][0-9A-HJKMNP-TV-Z]{25}$/.test(id)))
    })

    it('says the projects are the workspace\'s own once the projects\' switch is on (7.614.00)', async () => {
      assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, resolve: true }))[0], 200)
      const { acme } = await mine()
      const [status, { workspace }] = await current(acme.id)
      assert.deepEqual([status, workspace.deployment_shared, workspace.projects_shared], [200, true, false])
    })

    it('answers the workspace X-Workspace-Id names, 400 without it and one 404 for another id', async () => {
      const { juniper } = await mine()
      assert.deepEqual(await current(juniper.id), [200, { workspace: { ...juniper, platform_admin: false, trial: null,
        playbook: null, deployment_shared: true, projects_shared: true } }])
      assert.equal((await current())[0], 400)
      assert.deepEqual(await current('ws_01JCZZZZ0000000000000000Z9'), [404, { success: false, error: 'Workspace not found' }])
    })

    it('lists a workspace\'s members by sub, the creator\'s email filled in like Cognito\'s', async () => {
      const { acme } = await mine()
      const [status, body] = await members(acme.id)
      assert.equal(status, 200)
      assert.deepEqual(body.members.map(({ sub, role, email }) => [sub, role, email]),
        [[CALLER, 'admin', 'admin@example.com'], ['sub-viewer-demo', 'viewer', 'viewer@example.com']])
      assert.equal(body.next_cursor, null)
    })

    it('adds an existing account at once, then refuses it again (409); a new email gets an account', async () => {
      const { acme } = await mine()
      const [status, body] = await inWorkspace(acme.id, 'POST', '/me/workspaces/current/members', { email: 'editor@example.com', role: 'editor' })
      assert.deepEqual([status, body.member.sub, body.member.account], [201, 'sub-editor-demo', 'existing'])
      const again = await inWorkspace(acme.id, 'POST', '/me/workspaces/current/members', { email: 'editor@example.com', role: 'viewer' })
      assert.deepEqual(again, [409, { success: false, error: 'That person is already a member of this workspace' }])
      const created = await inWorkspace(acme.id, 'POST', '/me/workspaces/current/members', { email: 'new.person@example.com', role: 'viewer' })
      assert.deepEqual([created[0], created[1].member.account], [201, 'created'])
    })

    it('says an existing account was notified the first time only; a new account gets no notice of ours', async () => {
      const { acme } = await mine()
      const add = (email) => inWorkspace(acme.id, 'POST', '/me/workspaces/current/members', { email, role: 'editor' })
      const [, first] = await add('editor@example.com')
      assert.equal(first.member.notified, true)
      await inWorkspace(acme.id, 'DELETE', '/me/workspaces/current/members/sub-editor-demo')
      const [status, again] = await add('editor@example.com')
      assert.deepEqual([status, again.member.account, again.member.notified], [201, 'existing', false])
      const [, created] = await add('another.person@example.com')
      assert.deepEqual([created.member.account, created.member.notified], ['created', false])
    })

    it('changes a role, and refuses demoting or removing the last admin (409)', async () => {
      const { acme } = await mine()
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', member('sub-viewer-demo'), { role: 'editor' }), [200, { member: { sub: 'sub-viewer-demo', role: 'editor' } }])
      const lastAdmin = { success: false, error: 'A workspace needs an admin: make another member an admin first' }
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', member(CALLER), { role: 'viewer' }), [409, lastAdmin])
      assert.deepEqual(await inWorkspace(acme.id, 'DELETE', member(CALLER)), [409, lastAdmin])
    })

    it('lets an editor read and leave, but not manage (403)', async () => {
      const { juniper } = await mine()
      assert.equal((await members(juniper.id))[0], 200)
      assert.deepEqual(await inWorkspace(juniper.id, 'PUT', member('sub-editor-demo'), { role: 'viewer' }),
        [403, { success: false, error: 'Workspace admin access required' }])
      assert.deepEqual(await inWorkspace(juniper.id, 'DELETE', member(CALLER)), [200, { removed: CALLER }])
      assert.deepEqual(Object.keys(await mine()), ['acme'])
    })

    it('answers 404 for a member who is not one', async () => {
      const { acme } = await mine()
      assert.deepEqual(await inWorkspace(acme.id, 'DELETE', member('sub-nobody')), [404, { success: false, error: 'Member not found' }])
    })

    it('lists every workspace for a platform admin and creates one, the caller its admin; a taken slug is 409', async () => {
      const [created, body] = await call('POST', '/platform/workspaces', { name: 'Acme Outfitters Field Team', slug: 'acme-field' })
      assert.deepEqual([created, body.workspace.slug, body.workspace.role], [201, 'acme-field', 'admin'])
      const [, list] = await call('GET', '/platform/workspaces')
      assert.deepEqual(list.workspaces.map(({ slug }) => slug), ['acme', 'acme-field', 'juniper'])
      assert.deepEqual((await mine())['acme-field']?.role, 'admin')
      assert.deepEqual(await call('POST', '/platform/workspaces', { name: 'Again', slug: 'acme-field' }), [409, { success: false, error: 'That slug is taken: choose another' }])
    })

    it("answers the cost page (mock-costs.js): each workspace by name, the deployment's rows on the first page only, the range checked", async () => {
      const range = 'from=2026-10-01&to=2026-10-31'
      const [status, body] = await call('GET', `/platform/costs?${range}`)
      assert.equal(status, 200)
      assert.deepEqual([body.estimate, body.label, body.from, body.to, body.next_cursor],
        [true, 'Estimate from list prices, not a bill', '2026-10-01', '2026-10-31', null])
      assert.deepEqual(body.workspaces.map(({ slug, total }) => [slug, total.complete]), [['acme', true], ['juniper', false]])
      assert.deepEqual(body.workspaces[1].total.unpriced_models, ['model-beta'])
      assert.ok(body.workspaces.every(({ days }) => days.every(({ date }) => date >= '2026-10-01' && date <= '2026-10-31')))
      assert.ok('deleted_workspaces' in body.deployment && 'total' in body.unattributed)
      const [, later] = await call('GET', `/platform/costs?${range}&limit=1&cursor=1`)
      assert.deepEqual([later.workspaces.map(({ slug }) => slug), 'deployment' in later], [['juniper'], false])
      assert.equal((await call('GET', '/platform/costs?from=2026-01-01&to=2026-10-31'))[0], 400)
      assert.equal((await call('GET', '/platform/costs?from=2026-10-01&to=2099-01-01'))[0], 400)
    })

    it('lists every plugin the deployment offers as not enabled, to any member; 400 without the header', async () => {
      const { juniper } = await mine()
      const [status, body] = await inWorkspace(juniper.id, 'GET', PLUGINS)
      assert.equal(status, 200)
      assert.deepEqual(body.plugins.filter(({ enabled }) => enabled), [])
      assert.ok(body.plugins.some(({ id }) => id === 'webscraper'))
      assert.equal((await inWorkspace(undefined, 'GET', PLUGINS))[0], 400)
    })

    it('enables and disables a plugin in its workspace only (an editor 403); 404 for a plugin not offered', async () => {
      const { acme, juniper } = await mine()
      const [status, body] = await inWorkspace(acme.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: true })
      assert.equal(status, 200)
      assert.deepEqual({ id: body.plugin.id, enabled: body.plugin.enabled, by: body.plugin.enabled_by },
        { id: 'webscraper', enabled: true, by: 'sub-admin-demo' })
      const acmeList = (await inWorkspace(acme.id, 'GET', PLUGINS))[1].plugins
      const juniperList = (await inWorkspace(juniper.id, 'GET', PLUGINS))[1].plugins
      assert.deepEqual(acmeList.filter(({ enabled }) => enabled).map(({ id }) => id), ['webscraper'])
      assert.deepEqual(juniperList.filter(({ enabled }) => enabled), [])
      assert.equal((await inWorkspace(juniper.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: true }))[0], 403)
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: false }), [200, { plugin: { id: 'webscraper', enabled: false } }])
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', `${PLUGINS}/nope`, { enabled: false }), [404, { success: false, error: 'Plugin not found' }])
      assert.equal((await inWorkspace(acme.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: 'no' }))[0], 400)
    })

    it('refuses a disable from an editor (403)', async () => {
      const { juniper } = await mine()
      assert.deepEqual(await inWorkspace(juniper.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: false }),
        [403, { success: false, error: 'Workspace admin access required' }])
    })

    it('keeps a brand per workspace: its admin saves it, an editor reads it and is refused (403)', async () => {
      const { acme, juniper } = await mine()
      assert.deepEqual(await inWorkspace(acme.id, 'GET', BRAND), [200, EMPTY_BRAND])
      const saved = { ...EMPTY_BRAND, brand_name: 'Acme Outfitters Trail Gear', hashtags: ['#acme'] }
      assert.equal((await inWorkspace(acme.id, 'PUT', BRAND, saved))[0], 200)
      assert.deepEqual(await inWorkspace(acme.id, 'GET', BRAND), [200, saved])
      assert.deepEqual(await inWorkspace(juniper.id, 'GET', BRAND), [200, EMPTY_BRAND])
      assert.deepEqual(await inWorkspace(juniper.id, 'PUT', BRAND, saved), [403, { success: false, error: 'Workspace admin access required' }])
      // The deployment's brand, without the header, is not the workspace's.
      assert.notEqual((await inWorkspace(undefined, 'GET', BRAND))[1].brand_name, saved.brand_name)
    })

    it('exports a workspace for its admins: start, a status that moves on, a link once completed (mock-workspace-export.js)', async () => {
      const { acme, juniper } = await mine()
      assert.deepEqual(await inWorkspace(acme.id, 'GET', EXPORT), [200, { export: null }])
      assert.deepEqual(await inWorkspace(acme.id, 'POST', `${EXPORT}/link`, {}), [409, { success: false, error: NOT_DOWNLOADABLE }])
      const [started, { export: queued }] = await inWorkspace(acme.id, 'POST', EXPORT, {})
      assert.deepEqual([started, queued.status], [202, 'queued'])
      assert.match((await inWorkspace(acme.id, 'POST', EXPORT, {}))[1].error, /already running/)
      const seen = []
      for (let read = 0; read < 3; read += 1) seen.push((await inWorkspace(acme.id, 'GET', EXPORT))[1].export.status)
      assert.deepEqual(seen, ['queued', 'running', 'completed'])
      const [linked, { link }] = await inWorkspace(acme.id, 'POST', `${EXPORT}/link`, {})
      assert.deepEqual([linked, link.id, link.expires_in], [200, queued.id, 900])
      // An editor of juniper is refused every route; no header is the resolver's 400.
      for (const [method, path] of [['GET', EXPORT], ['POST', EXPORT], ['POST', `${EXPORT}/link`]]) {
        assert.deepEqual(await inWorkspace(juniper.id, method, path, method === 'POST' ? {} : undefined),
          [403, { success: false, error: 'Workspace admin access required' }])
      }
      assert.equal((await inWorkspace(undefined, 'GET', EXPORT))[0], 400)
    })

    it('renames the workspace for its admins, trimmed, the slug kept, and lists it by its new name', async () => {
      const { acme, juniper } = await mine()
      const renamed = { ...acme, name: 'Acme Trail Gear', platform_admin: false, trial: null, playbook: null,
        deployment_shared: true, projects_shared: true }
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', '/me/workspaces/current', { name: '  Acme Trail Gear  ' }), [200, { workspace: renamed }])
      assert.deepEqual((await mine()).acme, { ...acme, name: 'Acme Trail Gear' })
      for (const [name, error] of [['', 'name is required'], ['a'.repeat(81), 'name must be at most 80 characters'],
        ['Acme\tTrail', 'name must not contain control characters']]) {
        assert.deepEqual(await inWorkspace(acme.id, 'PUT', '/me/workspaces/current', { name }), [400, { success: false, error }])
      }
      assert.deepEqual(await inWorkspace(acme.id, 'PUT', '/me/workspaces/current', { name: 'Acme', slug: 'acme-2' }),
        [400, { success: false, error: 'Unknown field(s): slug' }])
      assert.deepEqual(await inWorkspace(juniper.id, 'PUT', '/me/workspaces/current', { name: 'Juniper' }),
        [403, { success: false, error: 'Workspace admin access required' }])
    })

    it('deletes the workspace for its admins once the slug is typed exactly, then answers its one 404 (mock-workspace-delete.js)', async () => {
      const { acme, juniper } = await mine()
      const DELETE = '/me/workspaces/current/delete'
      const basis = 'Team closed, ticket #123'
      assert.deepEqual(await inWorkspace(acme.id, 'POST', DELETE, { confirm_slug: 'acm', legal_basis: basis }),
        [400, { success: false, error: "Type the workspace's slug exactly to confirm the delete" }])
      assert.match((await inWorkspace(acme.id, 'POST', DELETE, { confirm_slug: 'acme', legal_basis: 'asked by vic@example.com' }))[1].error,
        /must not contain personal data/)
      assert.deepEqual(await inWorkspace(juniper.id, 'POST', DELETE, { confirm_slug: 'juniper', legal_basis: basis }),
        [403, { success: false, error: 'Workspace admin access required' }])
      await inWorkspace(acme.id, 'POST', EXPORT, {})
      assert.equal((await inWorkspace(acme.id, 'POST', DELETE, { confirm_slug: 'acme', legal_basis: basis }))[0], 409)
      // The export runs to its end (queued, running, completed on the reads), then the delete is taken.
      for (let read = 0; read < 2; read += 1) await inWorkspace(acme.id, 'GET', EXPORT)
      const [status, { delete: job }] = await inWorkspace(acme.id, 'POST', DELETE, { confirm_slug: 'acme', legal_basis: basis })
      assert.deepEqual([status, job.job_id, job.status, job.phase], [202, acme.id, 'waiting', 'fence'])
      assert.equal(Date.parse(job.fence_at) - Date.parse(job.requested_at), 21 * 60_000)
      assert.deepEqual(await current(acme.id), [404, { success: false, error: 'Workspace not found' }])
      // Still listed, as on the server until the job removes its rows.
      assert.ok('acme' in await mine())
    })

    it('lets a platform admin who is not a member enter as admin', async () => {
      const { juniper } = await mine()
      await inWorkspace(juniper.id, 'DELETE', member(CALLER))
      await assertEntersAsAdmin(juniper.id)
    })
  })

  it('refuses a switch that is not a boolean, or a member that is not a slug', async () => {
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: 'yes' }))[0], 400)
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, member: 7 }))[0], 400)
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, member: 'nowhere' }))[0], 400)
    assert.deepEqual(await call('PUT', '/__mock/workspaces', { enabled: false, member: 'acme' }),
      [400, { success: false, error: 'member needs enabled: true' }])
  })

  describe('member: acme (the cross-workspace check)', () => {
    let juniperId = ''
    before(async () => {
      await call('PUT', '/__mock/workspaces', { enabled: true })
      juniperId = (await mine()).juniper.id
      assert.deepEqual(await call('PUT', '/__mock/workspaces', { enabled: true, member: 'acme' }), [200, { enabled: true }])
    })
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it('lists acme only and refuses the platform routes', async () => {
      assert.deepEqual(Object.keys(await mine()), ['acme'])
      assert.equal((await call('GET', '/platform/workspaces'))[0], 403)
    })

    it("answers juniper's id with the one 404, as an id that names no workspace", async () => {
      const refused = [404, { success: false, error: 'Workspace not found' }]
      for (const id of [juniperId, 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ']) {
        assert.deepEqual(await current(id), refused)
        assert.deepEqual(await members(id), refused)
        assert.deepEqual(await inWorkspace(id, 'PUT', member('sub-editor-demo'), { role: 'viewer' }), refused)
        assert.deepEqual(await inWorkspace(id, 'DELETE', member('sub-editor-demo')), refused)
      }
    })

    it('restores the default when switched off', async () => {
      await call('PUT', '/__mock/workspaces', { enabled: false })
      assert.equal((await call('GET', '/platform/workspaces'))[0], 200)
    })
  })

  // A deployment born on workspaces, the projects' switch on (7.309.00; e2e/tests/workspace-first-run.spec.ts).
  describe('required: a deployment born on workspaces', () => {
    const born = (fields) => call('PUT', '/__mock/workspaces', { enabled: true, required: true, ...fields })
    const REQUIRED = 'Projects are kept in workspaces on this deployment: open a workspace first.'
    const REFUSED = [409, { success: false, error: REQUIRED, code: 'workspace_required' }]
    /** The platform's workspaces by slug, as a platform admin lists them. */
    async function platform() {
      const [, { workspaces }] = await call('GET', '/platform/workspaces')
      return Object.fromEntries(workspaces.map((workspace) => [workspace.slug, workspace]))
    }
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it('says a workspace is required, the caller in none; a platform admin lists both and enters one', async () => {
      assert.deepEqual(await born({}), [200, { enabled: true }])
      assert.deepEqual(await call('GET', '/me/workspaces'), [200, { workspaces: [], workspaces_required: true }])
      const { acme, juniper } = await platform()
      assert.ok(acme !== undefined && juniper !== undefined)
      await assertEntersAsAdmin(juniper.id)
    })

    it('refuses the projects list and create naming no workspace (409); a workspace gets its own', async () => {
      await born({})
      assert.deepEqual(await call('GET', '/projects'), REFUSED)
      assert.deepEqual(await call('POST', '/projects', { name: 'Trail maps' }), REFUSED)
      // A workspace the caller made is theirs (its admin): its own list, empty.
      const [, made] = await call('POST', '/platform/workspaces', { name: 'Field Team', slug: 'field-team' })
      assert.deepEqual(await inWorkspace(made.workspace.id, 'GET', '/projects'), [200, { projects: [] }])
    })

    it('answers a platform admin who is not a member the one 404 for a workspace\'s projects', async () => {
      await born({})
      const { juniper } = await platform()
      // The workspaces API lets them enter (as admin, elevated), the projects seam does not (elevate=False).
      const [entered, body] = await current(juniper.id)
      assert.deepEqual([entered, body.workspace.platform_admin], [200, true])
      const NOT_FOUND = [404, { success: false, error: 'Workspace not found' }]
      assert.deepEqual(await inWorkspace(juniper.id, 'GET', '/projects'), NOT_FOUND)
      assert.deepEqual(await inWorkspace(juniper.id, 'POST', '/projects', { name: 'Trail maps' }), NOT_FOUND)
    })

    it('has no workspace at all with empty; the first create makes the caller its admin', async () => {
      await born({ empty: true })
      assert.deepEqual(await call('GET', '/platform/workspaces'), [200, { workspaces: [], next_cursor: null }])
      const [created, body] = await call('POST', '/platform/workspaces', { name: 'Field Team', slug: 'field-team' })
      assert.deepEqual([created, body.workspace.role], [201, 'admin'])
      const [, listed] = await call('GET', '/me/workspaces')
      assert.deepEqual([listed.workspaces.map(({ slug, role }) => [slug, role]), listed.workspaces_required],
        [[['field-team', 'admin']], true])
    })

    it('with platformAdmin false refuses the platform routes and every entry (the one 404)', async () => {
      await born({})
      const { juniper } = await platform()
      await born({ platformAdmin: false })
      assert.equal((await call('GET', '/platform/workspaces'))[0], 403)
      assert.deepEqual(await current(juniper.id), [404, { success: false, error: 'Workspace not found' }])
      assert.deepEqual(await call('GET', '/me/workspaces'), [200, { workspaces: [], workspaces_required: true }])
    })

    it('with required "refusal" says it only by the 409: the list does not', async () => {
      await born({ required: 'refusal' })
      assert.deepEqual(await call('GET', '/me/workspaces'), [200, { workspaces: [] }])
      assert.deepEqual(await call('GET', '/projects'), REFUSED)
    })

    it('refuses fields it cannot take', async () => {
      const refused = [
        { enabled: true, required: 'yes' }, { enabled: false, required: true },
        { enabled: true, required: true, member: 'acme' }, { enabled: true, empty: true },
        { enabled: true, platformAdmin: false },
        { enabled: true, required: true, empty: 'no' }, { enabled: true, required: true, platformAdmin: 'no' },
      ]
      for (const body of refused) {
        assert.equal((await call('PUT', '/__mock/workspaces', body))[0], 400, JSON.stringify(body))
      }
    })

    it('restores the default when switched off: no workspace, no word of one, the projects answered', async () => {
      await born({ platformAdmin: false })
      await call('PUT', '/__mock/workspaces', { enabled: false })
      assert.deepEqual(await call('GET', '/me/workspaces'), [200, { workspaces: [] }])
      assert.equal((await call('GET', '/projects'))[0], 200)
      assert.equal((await call('GET', '/platform/workspaces'))[0], 200)
    })
  })

  // 7.606.00: a moved switch's `withDefault` lists default, where a whole source is erased (shared/erasure_scope.py
  // `whole_source_in`); the deployment then takes an erasure by email only (settings_handler.py
  // `_refuse_a_deployment_erasure_past_the_move`), as the erasure panels send them (erasure-panels-moved.spec.ts).
  describe('moved with withDefault: the erasures past the move', () => {
    const ERASURE = '/settings/erasure'
    const basis = { legal_basis: 'Erasure request (mock test)' }
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it('takes withDefault only with moved, as true or a role', async () => {
      const refused = await Promise.all([
        call('PUT', '/__mock/workspaces', { enabled: true, withDefault: true }),
        call('PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: 'owner' }),
      ])
      assert.deepEqual(refused.map(([status, body]) => [status, body.error]), [
        [400, 'withDefault needs moved: true'],
        [400, 'withDefault must be true or a role (admin, editor, viewer)'],
      ])
    })

    it('lists default with the caller as its admin, or the role given', async () => {
      await call('PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: 'editor' })
      assert.equal((await mine()).default?.role, 'editor')
      await call('PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: true })
      const { default: dflt, acme } = await mine()
      assert.deepEqual([dflt?.role, dflt?.id, acme?.role], ['admin', 'ws_01JCDEFA0000000000000000D1', 'admin'])
    })

    it("erases a whole source in default and in acme, each its own job listed there only, the lock each workspace's "
      + '(7.615.00)', async () => {
      await call('PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: true })
      const { default: dflt, acme } = await mine()
      const whole = { field: 'source', value: 'manual_import', confirm: 'manual_import', ...basis }
      const [status, { job }] = await inWorkspace(dflt.id, 'POST', ERASURE, whole)
      assert.deepEqual([status, job.workspace_id, job.source], [202, dflt.id, 'manual_import'])
      const [, list] = await inWorkspace(dflt.id, 'GET', ERASURE)
      assert.deepEqual([list.sources.includes('manual_import'), list.jobs.map((row) => row.job_id)], [true, [job.job_id]])
      // Acme's own (7.615.00): its job, in its own list, never default's.
      const [acmeStatus, { job: acmeJob }] = await inWorkspace(acme.id, 'POST', ERASURE, whole)
      const [, acmeList] = await inWorkspace(acme.id, 'GET', ERASURE)
      assert.deepEqual([acmeStatus, acmeJob.workspace_id, acmeList.jobs.map((row) => row.job_id)],
        [202, acme.id, [acmeJob.job_id]])
    })

    it('takes an erasure by email without a workspace, and refuses any other there with moved_into_default', async () => {
      await call('PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: true })
      const email = await call('POST', ERASURE, { field: 'email', value: 'casey.moved@example.com', ...basis })
      const author = await call('POST', ERASURE, { field: 'author', value: 'Casey M.', ...basis })
      const whole = await call('POST', ERASURE, { field: 'source', value: 'sales_csv', confirm: 'sales_csv', ...basis })
      assert.deepEqual([email[0], author[0], author[1].code, whole[0], whole[1].code],
        [202, 409, 'moved_into_default', 409, 'moved_into_default'])
      assert.match(whole[1].error, /erase a whole source from the default workspace/)
    })

    it('takes a whole source without a workspace again once the switch is not moved', async () => {
      await call('PUT', '/__mock/workspaces', { enabled: true })
      const whole = await call('POST', ERASURE, { field: 'source', value: 'feedback_form', confirm: 'feedback_form', ...basis })
      assert.equal(whole[0], 202)
    })
  })
})

describe('mock deployment-wide settings, without X-Workspace-Id', () => {
  it('reads and saves the deployment\'s brand, as before workspaces', async () => {
    const [, before] = await inWorkspace(undefined, 'GET', BRAND)
    const changed = { ...EMPTY_BRAND, brand_name: 'Juniper Trail Co. Outfitters' }
    assert.equal((await inWorkspace(undefined, 'PUT', BRAND, changed))[0], 200)
    assert.equal((await inWorkspace(undefined, 'GET', BRAND))[1].brand_name, changed.brand_name)
    // A blank header is no workspace, as request_workspace.py reads it.
    assert.equal((await inWorkspace(' ', 'GET', BRAND))[1].brand_name, changed.brand_name)
    await inWorkspace(undefined, 'PUT', BRAND, before)
  })

  it('names no deployment default model, as a deployment pinned without -c defaultModelId', async () => {
    const [status, body] = await call('GET', '/settings/model')
    assert.deepEqual([status, body.deployment_default], [200, null])
  })
})

describe('mock platform-admin grant and revoke', () => {
  before(async () => {
    // A second administrator to grant it to (deleted again below).
    await call('POST', '/users', { username: 'second-admin', email: 'second.admin@example.com', group: 'admins' })
  })
  after(async () => { await call('DELETE', '/users/second-admin') })

  it('grants an administrator, refuses a plain user (400), and refuses revoking the last one (409)', async () => {
    assert.equal((await call('PUT', '/users/viewer-demo/platform-admin', { platform_admin: true }))[0], 400)
    assert.deepEqual((await call('PUT', '/users/second-admin/platform-admin', { platform_admin: true }))[1].message, 'Platform admin granted')
    assert.deepEqual((await call('PUT', '/users/second-admin/platform-admin', { platform_admin: false }))[1].message, 'Platform admin revoked')
    assert.deepEqual(await call('PUT', '/users/admin-demo/platform-admin', { platform_admin: false }),
      [409, { success: false, error: 'This is the last enabled platform admin: make another administrator a platform admin first.' }])
  })
})

// A trial workspace (7.71.00, mock-trials.js): created with its end, extended or converted by a platform admin; a paused
// one refuses a plugin's enable until then. Nothing is ever deleted.
describe('mock trial workspaces', () => {
  after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

  it('creates a trial that ends after its days, lists it, extends it and converts it', async () => {
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true }))[0], 200)
    const [status, { workspace }] = await call('POST', '/platform/workspaces',
      { name: 'Example Trial', slug: 'example-trial', trial: { days: 14, pack: { forms: ['workshop'], categories: true, playbooks: false } } })
    assert.equal(status, 201)
    assert.equal(workspace.trial.days, 14)
    const [, list] = await call('GET', '/platform/workspaces')
    assert.equal(list.workspaces.find((row) => row.id === workspace.id).trial.expires_at, workspace.trial.expires_at)
    const [, extended] = await call('POST', `/platform/workspaces/${workspace.id}/trial/extend`, { days: 30 })
    assert.equal(Date.parse(extended.trial.expires_at) - Date.parse(workspace.trial.expires_at), 30 * 86_400_000)
    assert.equal((await call('POST', `/platform/workspaces/${workspace.id}/trial/extend`, { days: 7 }))[0], 400)
    const [, converted] = await call('POST', `/platform/workspaces/${workspace.id}/trial/convert`, {})
    assert.equal(converted.trial.converted_by, CALLER)
    assert.equal((await call('POST', `/platform/workspaces/${workspace.id}/trial/extend`, { days: 30 }))[0], 409)
    assert.equal((await call('POST', '/platform/workspaces', { name: 'Bad', slug: 'bad-trial', trial: { days: 90 } }))[0], 400)
  })

  it('a paused trial says so to its members and refuses a plugin enable until a platform admin extends it', async () => {
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, trial: 'paused' }))[0], 200)
    const { acme } = await mine()
    const [, { workspace }] = await current(acme.id)
    assert.deepEqual(workspace.trial.paused, { plugins: 2, forms: 1 })
    const [status, refused] = await inWorkspace(acme.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: true })
    assert.deepEqual([status, refused.code], [409, 'trial_paused'])
    const [, extended] = await call('POST', `/platform/workspaces/${acme.id}/trial/extend`, { days: 14 })
    assert.equal(extended.trial.paused, null)
    assert.equal((await inWorkspace(acme.id, 'PUT', `${PLUGINS}/webscraper`, { enabled: true }))[0], 200)
    assert.equal((await call('POST', '/platform/workspaces/ws_01JCNOTATRIAL00000000000000/trial/convert', {}))[0], 404)
  })

  it('suggests a playbook to a member added with one', async () => {
    assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true, trial: 'running' }))[0], 200)
    const { acme } = await mine()
    const [added, body] = await inWorkspace(acme.id, 'POST', '/me/workspaces/current/members',
      { email: 'new.member@example.com', role: 'viewer', playbook: 'qa' })
    assert.deepEqual([added, body.member.playbook], [201, 'qa'])
    assert.equal((await inWorkspace(acme.id, 'POST', '/me/workspaces/current/members',
      { email: 'other@example.com', role: 'viewer', playbook: 'ceo' }))[0], 400)
  })
})
