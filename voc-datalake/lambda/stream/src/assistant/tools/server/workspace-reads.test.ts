/**
 * (B) slice 1: search_feedback and get_source_run read a workspace's own rows only for a verified member
 * (read-scope.ts), refuse a named workspace nobody verified and read nothing, and keep the deployment's rows when no
 * workspace is named.
 */
import { describe, expect, it } from 'vitest';
import { NOT_A_MEMBER_TO_READ } from '../read-scope.js';
import { fakeContext, fakeDeps, serverTool, UNSET_ROW } from '../test-fixtures.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const inWorkspace = { 'voc:workspace': WS };

describe('get_source_run in a workspace', () => {
  function recorder() {
    const reads: unknown[] = [];
    const deps = fakeDeps({}, {
      readSourceRun: (source, executionId, workspace) => { reads.push([source, executionId, workspace]); return Promise.resolve(UNSET_ROW.value); },
    });
    return { reads, tool: serverTool(deps, 'get_source_run') };
  }

  it('reads a member\'s workspace runs', async () => {
    const { reads, tool } = recorder();
    const ctx = fakeContext('scrapers', {}, { isAdmin: true, claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'workspace', workspace: WS } });
    await tool.execute({ source: 's3_import' }, ctx);
    expect(reads).toStrictEqual([['s3_import', undefined, WS]]);
  });

  it('refuses a named workspace that was not verified (an admin who is not a member too) and reads nothing', async () => {
    const { reads, tool } = recorder();
    const ctx = fakeContext('scrapers', {}, { isAdmin: true, claims: { sub: 's', 'cognito:groups': '[platform-admins]', ...inWorkspace }, readScope: { kind: 'refused' } });
    await expect(tool.execute({ source: 's3_import' }, ctx)).rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
    expect(reads).toStrictEqual([]);
  });

  it('reads the deployment\'s runs when no workspace is named', async () => {
    const { reads, tool } = recorder();
    await tool.execute({ source: 's3_import' }, fakeContext('scrapers', {}, { isAdmin: true, readScope: { kind: 'deployment' } }));
    expect(reads).toStrictEqual([['s3_import', undefined, undefined]]);
  });
});

describe('search_feedback in a workspace', () => {
  function recorder() {
    const searches: unknown[] = [];
    const deps = fakeDeps({
      'GET /feedback/access': { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] },
    }, {
      searchFeedback: (_input, filters) => { searches.push(filters.workspace); return Promise.resolve({ items: [], formatted: 'none' }); },
    });
    return { searches, calls: deps.calls, tool: serverTool(deps, 'search_feedback') };
  }

  it('searches a member\'s workspace', async () => {
    const { searches, tool } = recorder();
    await tool.execute({ query: 'late' }, fakeContext('dashboard', {}, { claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'workspace', workspace: WS } }));
    expect(searches).toStrictEqual([WS]);
  });

  it('refuses a named workspace that was not verified, before any read', async () => {
    const { searches, calls, tool } = recorder();
    await expect(tool.execute({ query: 'late' }, fakeContext('dashboard', {}, { claims: { sub: 's', ...inWorkspace }, readScope: { kind: 'refused' } })))
      .rejects.toMatchObject({ code: 'not_permitted', message: NOT_A_MEMBER_TO_READ });
    // Not even the category scope's read (GET /feedback/access).
    expect([searches, calls]).toStrictEqual([[], []]);
  });

  it('searches the deployment when no workspace is named', async () => {
    const { searches, tool } = recorder();
    await tool.execute({ query: 'late' }, fakeContext('dashboard', {}, { readScope: { kind: 'deployment' } }));
    expect(searches).toStrictEqual([undefined]);
  });
});
