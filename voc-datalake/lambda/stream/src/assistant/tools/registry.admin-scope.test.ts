/**
 * 8.00.00 (G5): the assistant offers its admin-only packs and tools to an administrator of the scope the request acts
 * in, as the domain APIs judge it: outside a workspace the deployment's `admins` group; inside one the caller's own
 * `admin` role there (lambda/shared/request_workspace.py `require_settings_admin`: the `admins` group grants nothing
 * there). The user directory (`/users`, `require_admin`) is the `admins` group's in every scope. Before, every gate read
 * the `admins` group alone: a workspace admin outside it lost save_categories, the data-source and settings tools, and a
 * deployment admin who is a viewer of the workspace was offered writes its routes refuse.
 */
import { describe, expect, it } from 'vitest';
import {
  ADMIN_ONLY_CLIENT_TOOLS, ADMIN_ONLY_PACKS, ADMIN_ONLY_SERVER_TOOLS, adminRightsOf, holdsAdminFor, packsForPage,
  type PageKind,
} from '../contract.js';
import type { ToolsetOptions } from '../types.js';
import { buildCatalogue } from './catalogue.js';
import { selectToolset } from './registry.js';
import { clientToolLookup, fakeContext, fakeDeps, serverTool } from './test-fixtures.js';

const catalogue = buildCatalogue(fakeDeps());
const ADMIN_ONLY_TOOLS: ReadonlySet<string> = new Set<string>([...ADMIN_ONLY_CLIENT_TOOLS, ...ADMIN_ONLY_SERVER_TOOLS]);

/** A workspace's own admin outside the `admins` group. */
const WORKSPACE_ADMIN = { isAdmin: true, deploymentAdmin: false } as const;
/** A viewer (or editor) of the workspace who is in the deployment's `admins` group. */
const DEPLOYMENT_ADMIN_VIEWER = { isAdmin: false, deploymentAdmin: true } as const;
/** A viewer of the workspace outside the `admins` group. */
const VIEWER = { isAdmin: false, deploymentAdmin: false } as const;

function offered(kind: PageKind, rights: Pick<ToolsetOptions, 'isAdmin' | 'deploymentAdmin'>, alsoInclude: string[] = []) {
  const options: ToolsetOptions = { page: { kind, path: '/' }, ...rights, webSearch: false, alsoInclude };
  return selectToolset(catalogue, options);
}

const USER_DIRECTORY = ['list_users', 'create_user', 'create_users', 'update_user'];
const SCOPE_SETTINGS = ['get_categories_config', 'get_brand_settings', 'save_brand_settings', 'get_user_access'];
const DATA_SOURCE_WRITES = ['create_scraper', 'update_scraper', 'run_scraper', 'create_app_connector', 'run_source', 'import_reviews'];

describe('holdsAdminFor', () => {
  it('asks the scope\'s admin by default, the `admins` group for the user directory, both for set_user_access', () => {
    const rights = (scope: boolean, deployment: boolean) => ({ scope, deployment });
    expect(['save_categories', 'create_scraper', 'get_user_access', 'create_participant_list']
      .map((name) => [holdsAdminFor(name, rights(true, false)), holdsAdminFor(name, rights(false, true))]))
      .toStrictEqual([[true, false], [true, false], [true, false], [true, false]]);
    expect(USER_DIRECTORY.map((name) => [holdsAdminFor(name, rights(true, false)), holdsAdminFor(name, rights(false, true))]))
      .toStrictEqual(USER_DIRECTORY.map(() => [false, true]));
    expect([rights(true, true), rights(true, false), rights(false, true)].map((r) => holdsAdminFor('set_user_access', r)))
      .toStrictEqual([true, false, false]);
  });

  it('names only admin-only tools as needing the `admins` group', () => {
    expect([...USER_DIRECTORY, 'set_user_access'].filter((name) => !ADMIN_ONLY_TOOLS.has(name))).toStrictEqual([]);
  });

  it('reads an absent deploymentAdmin as the scope\'s admin (a run outside any workspace)', () => {
    expect([adminRightsOf({ isAdmin: true }), adminRightsOf({ isAdmin: false })])
      .toStrictEqual([{ scope: true, deployment: true }, { scope: false, deployment: false }]);
    expect(adminRightsOf({ isAdmin: true, deploymentAdmin: false })).toStrictEqual({ scope: true, deployment: false });
  });
});

describe('packsForPage by the scope\'s admin', () => {
  it('makes the participants pack admin-only beside settings', () => {
    expect(ADMIN_ONLY_PACKS).toStrictEqual(['settings', 'participants']);
  });

  it('gives a workspace admin every admin pack', () => {
    expect(packsForPage('settings', true, false)).toStrictEqual(['core', 'settings', 'company']);
    expect(packsForPage('participants', true, false)).toStrictEqual(['core', 'participants']);
  });

  it('gives a viewer none, a deployment admin viewer only the user directory\'s', () => {
    expect(packsForPage('settings', false, false)).toStrictEqual(['core', 'company']);
    expect(packsForPage('settings', false, true)).toStrictEqual(['core', 'settings', 'company']);
    expect(packsForPage('participants', false, true)).toStrictEqual(['core']);
  });
});

describe('the toolset of a workspace admin outside the `admins` group', () => {
  it('offers the scope\'s admin tools: categories, data sources', () => {
    expect(offered('dashboard', WORKSPACE_ADMIN).byName.has('save_categories')).toBe(true);
    const scrapers = offered('scrapers', WORKSPACE_ADMIN);
    expect(DATA_SOURCE_WRITES.filter((name) => !scrapers.byName.has(name))).toStrictEqual([]);
    expect(scrapers.byName.has('analyze_scraper_url')).toBe(true);
  });

  it('offers the scope\'s admin tools: settings, agents, participants', () => {
    const settings = offered('settings', WORKSPACE_ADMIN);
    expect(SCOPE_SETTINGS.filter((name) => !settings.byName.has(name))).toStrictEqual([]);
    expect(settings.byName.has('update_company_context')).toBe(true);
    expect(offered('agent', WORKSPACE_ADMIN).byName.has('create_agent')).toBe(true);
    expect(offered('participants', WORKSPACE_ADMIN).byName.has('add_participants')).toBe(true);
  });

  it('keeps the deployment\'s user directory from them, set_user_access included, even when the thread names it', () => {
    const settings = offered('settings', WORKSPACE_ADMIN, [...USER_DIRECTORY, 'set_user_access']);
    expect([...USER_DIRECTORY, 'set_user_access'].filter((name) => settings.byName.has(name))).toStrictEqual([]);
  });
});

describe('the toolset of a deployment admin who is a viewer of the workspace', () => {
  it('offers none of the workspace\'s admin tools, even when the thread names them', () => {
    expect(offered('dashboard', DEPLOYMENT_ADMIN_VIEWER, ['save_categories']).byName.has('save_categories')).toBe(false);
    const scrapers = offered('scrapers', DEPLOYMENT_ADMIN_VIEWER, DATA_SOURCE_WRITES);
    expect(DATA_SOURCE_WRITES.filter((name) => scrapers.byName.has(name))).toStrictEqual([]);
    expect(offered('agent', DEPLOYMENT_ADMIN_VIEWER).byName.has('create_agent')).toBe(false);
    expect(offered('participants', DEPLOYMENT_ADMIN_VIEWER).byName.has('list_participant_lists')).toBe(false);
  });

  it('offers the user directory alone of the settings pack', () => {
    const settings = offered('settings', DEPLOYMENT_ADMIN_VIEWER);
    expect(USER_DIRECTORY.filter((name) => !settings.byName.has(name))).toStrictEqual([]);
    expect([...SCOPE_SETTINGS, 'set_user_access', 'update_company_context'].filter((name) => settings.byName.has(name)))
      .toStrictEqual([]);
  });
});

describe('the toolset of a viewer outside the `admins` group', () => {
  it('offers no admin-only tool anywhere', () => {
    for (const kind of ['dashboard', 'scrapers', 'settings', 'agent', 'participants', 'chat'] as const) {
      const names = offered(kind, VIEWER).tools.map((tool) => tool.name);
      expect(names.filter((name) => ADMIN_ONLY_TOOLS.has(name))).toStrictEqual([]);
    }
  });
});

describe('the refusals when called', () => {
  it('refuses an admin-only write to a caller without the admin it needs, before any card', () => {
    const tool = clientToolLookup();
    const viewer = fakeContext('dashboard', {}, { isAdmin: false, deploymentAdmin: true });
    expect(tool('save_categories').validate({ categories: [] }, viewer))
      .toStrictEqual({ ok: false, error: 'save_categories is only available to administrators.' });
    const workspaceAdmin = fakeContext('settings', {}, { isAdmin: true, deploymentAdmin: false });
    expect(tool('create_user').validate({}, workspaceAdmin))
      .toStrictEqual({ ok: false, error: 'create_user is only available to administrators.' });
  });

  it('refuses list_users to a workspace admin outside `admins` before any invoke, and get_user_access to a viewer', async () => {
    const deps = fakeDeps({ 'GET /users': { users: [] } });
    const workspaceAdmin = fakeContext('settings', {}, { isAdmin: true, deploymentAdmin: false });
    await expect(serverTool(deps, 'list_users').execute({}, workspaceAdmin)).rejects.toMatchObject({ code: 'not_permitted' });
    const viewer = fakeContext('settings', {}, { isAdmin: false, deploymentAdmin: true });
    await expect(serverTool(deps, 'get_user_access').execute({ username: 'ana' }, viewer))
      .rejects.toMatchObject({ code: 'not_permitted' });
    expect(deps.calls).toStrictEqual([]);
  });
});
