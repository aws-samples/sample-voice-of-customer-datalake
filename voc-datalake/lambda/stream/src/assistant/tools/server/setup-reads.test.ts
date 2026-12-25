/**
 * The setup reads (7.247.00): list_scrapers, get_scraper_status and list_review_site_methods read a workspace's only for
 * a verified member (read-scope.ts), from the chat as anywhere, and refuse before any call otherwise (plan_lookup too);
 * list_import_runs, the recent import runs, for administrators, without who ran them.
 */
import { describe, expect, it } from 'vitest';
import { NOT_A_MEMBER_TO_READ } from '../read-scope.js';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const inWorkspace = { 'voc:workspace': WS };

describe('the setup reads in a workspace (list_scrapers, get_scraper_status, list_review_site_methods)', () => {
  const ROUTES = {
    'GET /scrapers': { scrapers: [{ id: 'lumen_ios', name: 'Lumen iOS', enabled: true }] },
    'GET /scrapers/connectors': { connectors: [] },
    'GET /scrapers/lumen_ios/status': { status: 'running', pages_scraped: 2 },
    'GET /scrapers/review-methods': { methods: [] },
  };
  const runs = [
    ['list_scrapers', {}, 'Lumen iOS'],
    ['get_scraper_status', { scraper_id: 'lumen_ios' }, 'running'],
    ['list_review_site_methods', {}, 'sites'],
  ] as const;

  it('each setup read reads a verified member\'s workspace from the chat', async () => {
    for (const [name, input, shown] of runs) {
      const deps = fakeDeps(ROUTES);
      const ctx = fakeContext('chat', {}, { claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'workspace', workspace: WS } });
      const result = await serverTool(deps, name).execute(input, ctx);
      expect(deps.calls.length, name).toBeGreaterThan(0);
      expect(result.content, name).toContain(shown);
    }
  });

  it('each setup read refuses a scope that was not verified (a non-member\'s chat) before any call', async () => {
    for (const [name, input] of runs) {
      const deps = fakeDeps(ROUTES);
      const ctx = fakeContext('chat', {}, { isAdmin: true, claims: { sub: 's', 'cognito:groups': '[platform-admins]', ...inWorkspace }, readScope: { kind: 'refused' } });
      await expect(serverTool(deps, name).execute(input, ctx), name).rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
      expect(deps.calls, name).toStrictEqual([]);
    }
  });

  it('each setup read reads the deployment\'s when no workspace is named', async () => {
    for (const [name, input] of runs) {
      const deps = fakeDeps(ROUTES);
      await serverTool(deps, name).execute(input, fakeContext('chat', {}, { readScope: { kind: 'deployment' } }));
      expect(deps.calls.length, name).toBeGreaterThan(0);
    }
  });
});

describe('list_import_runs (the recent import runs, administrators)', () => {
  const RUN = {
    run_id: '0b6c7d4e-1f2a-4b3c-8d9e-0f1a2b3c4d5e', method: 'csv', source: 'csv_upload', source_id: 'lumen_csv',
    actor: 'sub-1', actor_email: 'admin@example.com', started_at: '2026-12-02T20:00:00Z', finished_at: '',
    status: 'running', counts: { received: 10, imported: 4, skipped: 0, duplicate: 1, failed: 0 },
    warning_count: 0, error_count: 0, truncated: false, raw_s3_key: 'raw/csv_upload/x.csv',
  };
  const deps = () => fakeDeps({ 'GET /scrapers/manual/history': { runs: [RUN], next_cursor: null } });

  it('reads the runs for a deployment administrator who is a verified member, as the API lists them, without who ran them', async () => {
    const fake = deps();
    const ctx = fakeContext('chat', {}, { isAdmin: true, claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'workspace', workspace: WS } });
    const result = await serverTool(fake, 'list_import_runs').execute({}, ctx);
    expect(JSON.parse(result.content)).toStrictEqual({ count: 1, runs: [{
      // No finished_at while it runs (an empty text is left out), no actor, no S3 key.
      run_id: RUN.run_id, method: 'csv', source: 'csv_upload', source_id: 'lumen_csv', started_at: RUN.started_at,
      status: 'running', counts: RUN.counts, warning_count: 0, error_count: 0,
    }] });
    expect(fake.calls.map(({ call }) => [call.fn, call.method, call.path, call.query])).toStrictEqual([
      ['manualImport', 'GET', '/scrapers/manual/history', { limit: 10 }],
    ]);
  });

  it('refuses a non-administrator and a scope that was not verified, before any call', async () => {
    const fake = deps();
    await expect(serverTool(fake, 'list_import_runs').execute({}, fakeContext('chat', {}, { readScope: { kind: 'deployment' } })))
      .rejects.toMatchObject({ code: 'not_permitted' });
    const refused = fakeContext('chat', {}, { isAdmin: true, claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'refused' } });
    await expect(serverTool(fake, 'list_import_runs').execute({}, refused)).rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
    expect(fake.calls).toStrictEqual([]);
  });

  it('takes a limit of 1 to 25', async () => {
    const fake = deps();
    const admin = fakeContext('chat', {}, { isAdmin: true, readScope: { kind: 'deployment' } });
    const tool = serverTool(fake, 'list_import_runs');
    await tool.execute({ limit: 1 }, admin);
    await tool.execute({ limit: 25 }, admin);
    for (const limit of [0, 26]) await expect(tool.execute({ limit }, admin)).rejects.toMatchObject({ code: 'invalid_input' });
    expect(fake.calls.map(({ call }) => call.query)).toStrictEqual([{ limit: 1 }, { limit: 25 }]);
  });
});

describe('plan_lookup in a workspace', () => {
  it('refuses list_scrapers through plan_lookup for a scope that was not verified, before any call', async () => {
    const deps = fakeDeps({ 'GET /scrapers': { scrapers: [] }, 'GET /scrapers/connectors': { connectors: [] } });
    const ctx = fakeContext('chat', {}, { claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'refused' } });
    await expect(serverTool(deps, 'plan_lookup').execute({ tool: 'list_scrapers', args: {} }, ctx))
      .rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
    expect(deps.calls).toStrictEqual([]);
  });
});

describe('list_source_runs (when each source last ran, administrators)', () => {
  const ROWS: Record<string, Record<string, unknown>[]> = {
    app_reviews_ios: [
      { sk: 'exec-3', status: 'running', started_at: '2026-12-02T23:00:00Z' },
      { sk: 'exec-2', status: 'completed', started_at: '2026-12-02T18:00:00Z', completed_at: '2026-12-02T18:04:00Z', items_found: 40 },
    ],
    app_reviews_android: [{ sk: 'exec-9', status: 'completed', started_at: '2026-12-02T17:00:00Z', items_found: 12, app_id: 'com.example.lumen' }],
    github_issues: [{ sk: 'exec-5', status: 'error', started_at: '2026-12-02T16:00:00Z', errors: ['Traceback: token=secret', 'ValueError'] }],
    s3_import: [{ sk: 'exec-7', status: 'running', started_at: '2026-12-02T21:00:00Z' }],
  };
  // 2026-12-02T23:30:00Z: exec-3 started 30 minutes ago (running), exec-7 two and a half hours ago (over an hour).
  const NOW_MS = Date.parse('2026-12-02T23:30:00Z');
  function recorder() {
    const reads: unknown[] = [];
    const deps = fakeDeps({}, {
      nowMs: () => NOW_MS,
      readRecentSourceRuns: (source, limit, workspace) => {
        reads.push([source, limit, workspace]);
        return Promise.resolve((ROWS[source] ?? []).slice(0, limit));
      },
    });
    return { reads, tool: serverTool(deps, 'list_source_runs') };
  }
  const inMembersWorkspace = fakeContext('chat', {}, { isAdmin: true, claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'workspace', workspace: WS } });
  const inDeployment = fakeContext('chat', {}, { isAdmin: true, readScope: { kind: 'deployment' } });

  it('answers each source\'s newest run with no execution id, no_manual_run for one with none, in a member\'s workspace', async () => {
    const { reads, tool } = recorder();
    const answer: unknown = JSON.parse((await tool.execute({}, inMembersWorkspace)).content);
    expect(Reflect.get(Object(answer), 'sources')).toStrictEqual(expect.arrayContaining([
      expect.objectContaining({ source: 'app_reviews_ios', execution_id: 'exec-3', status: 'running' }),
      expect.objectContaining({ source: 'app_reviews_android', execution_id: 'exec-9', status: 'completed', items_found: 12, app_id: 'com.example.lumen' }),
      { source: 'web_reviews', status: 'no_manual_run' },
    ]));
    expect(String(Reflect.get(Object(answer), 'note'))).toContain('a scheduled import leaves none');
    expect(reads.every((read) => Array.isArray(read) && read[1] === 1 && read[2] === WS)).toBe(true);
    expect(reads).toHaveLength(6);
  });

  it('flags a run still running an hour after it started as a doubt (never stopped), and shows its errors redacted', async () => {
    const { tool } = recorder();
    const answer: unknown = JSON.parse((await tool.execute({}, inDeployment)).content);
    const sources: unknown = Reflect.get(Object(answer), 'sources');
    const of = (source: string): unknown => (Array.isArray(sources) ? sources.find((run) => Reflect.get(Object(run), 'source') === source) : undefined);
    // Still `running`, never called stopped: a long run may still be going in parts.
    expect([of('s3_import'), of('app_reviews_ios')]).toMatchObject([{ status: 'running', running_over_an_hour: true }, { status: 'running' }]);
    expect(of('app_reviews_ios')).not.toHaveProperty('running_over_an_hour');
    expect(of('github_issues')).toMatchObject({ status: 'error', error_count: 2, errors: ['error details withheld', 'ValueError'] });
  });

  it('answers the other sources when one source\'s read fails, that one unreadable', async () => {
    const deps = fakeDeps({}, {
      readRecentSourceRuns: (source) => (source === 'web_reviews' ? Promise.reject(new Error('throttled')) : Promise.resolve([])),
    });
    const answer: unknown = JSON.parse((await serverTool(deps, 'list_source_runs').execute({}, inDeployment)).content);
    expect(Reflect.get(Object(answer), 'sources')).toStrictEqual(expect.arrayContaining([
      { source: 'web_reviews', status: 'unreadable' }, { source: 's3_import', status: 'no_manual_run' },
    ]));
  });

  it('answers one source\'s newest runs, five by default', async () => {
    const { reads, tool } = recorder();
    const answer: unknown = JSON.parse((await tool.execute({ source: 'app_reviews_ios' }, inDeployment)).content);
    expect(Reflect.get(Object(answer), 'runs')).toStrictEqual([
      expect.objectContaining({ execution_id: 'exec-3', status: 'running' }),
      expect.objectContaining({ execution_id: 'exec-2', status: 'completed', items_found: 40 }),
    ]);
    expect(reads).toStrictEqual([['app_reviews_ios', 5, undefined]]);
  });

  it('refuses a non-administrator and a scope that was not verified before any read, a limit over 10 and a limit without a source', async () => {
    const { reads, tool } = recorder();
    // A non-administrator is refused before the input is read, bad input or not.
    await expect(tool.execute({ limit: 3 }, fakeContext('chat', {}, { readScope: { kind: 'deployment' } }))).rejects.toMatchObject({ code: 'not_permitted' });
    const refused = fakeContext('chat', {}, { isAdmin: true, claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'refused' } });
    await expect(tool.execute({}, refused)).rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
    for (const bad of [{ source: 's3_import', limit: 11 }, { limit: 3 }]) {
      await expect(tool.execute(bad, inDeployment)).rejects.toMatchObject({ code: 'invalid_input' });
    }
    expect(reads).toStrictEqual([]);
  });
});
