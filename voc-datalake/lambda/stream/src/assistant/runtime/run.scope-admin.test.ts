/**
 * 8.00.00 (G5): a chat run offers its admin-only packs and tools by the caller's admin where the request acts, read
 * with its membership at the run's start (session/workspace-member.ts `resolveRunMember`): inside a workspace the
 * caller's own role there, never the deployment's `admins` group, which keeps only the user directory (contract.ts
 * `holdsAdminFor`). The toolset asked for, the run's context and the system prompt all say the same.
 */
import { describe, expect, it } from 'vitest';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { emptySessionStore, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness, silenceConsole } from './__fixtures__/harness.js';
import { FIXTURE_WS, membershipWithRoles } from './__fixtures__/membership.js';
import type { ToolsetOptions } from '../types.js';
import { nth } from '../../lib/nth-fixtures.js';

silenceConsole();

const ROLES = membershipWithRoles({ 'ws-admin': 'admin', 'ws-viewer': 'viewer' });

interface Seen {
  options: Pick<ToolsetOptions, 'isAdmin' | 'deploymentAdmin'>;
  prompt: string;
}

/** What a run of `sub` (in `groups`) asked for its toolset and told the model, in FIXTURE_WS or in no workspace. */
async function seenBy(sub: string, groups: string, workspace: string | undefined, sessions = true): Promise<Seen> {
  const h = harness([{ text: 'done' }]);
  const deps: RuntimeDeps = {
    ...h.deps,
    ...(sessions ? { sessions: { store: emptySessionStore, nowMs: () => 0, membership: ROLES } } : {}),
  };
  const event = lambdaEvent(runBody({ forwardedProps: { page: { kind: 'settings', path: '/admin' } } }),
    { sub, 'cognito:groups': groups });
  event.headers = { origin: 'https://app.example.com', ...(workspace === undefined ? {} : { 'X-Workspace-Id': workspace }) };
  const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
  await persisted;
  const { isAdmin, deploymentAdmin } = nth(h.toolsetOptions, 0);
  return { options: { isAdmin, deploymentAdmin }, prompt: nth(h.calls, 0).systemSuffix ?? '' };
}

describe("a chat run's admin", () => {
  it("is a workspace admin's own role there, outside the `admins` group", async () => {
    const seen = await seenBy('ws-admin', 'users', FIXTURE_WS);
    expect(seen.options).toStrictEqual({ isAdmin: true, deploymentAdmin: false });
    expect(seen.prompt).toContain('The user is an administrator.');
  });

  it('is not a viewer of the workspace who is in the `admins` group: only the user directory stays theirs', async () => {
    const seen = await seenBy('ws-viewer', '[users admins]', FIXTURE_WS);
    expect(seen.options).toStrictEqual({ isAdmin: false, deploymentAdmin: true });
    expect(seen.prompt).toContain('The user is not an administrator of this workspace');
    expect(seen.prompt).toContain('list_users, create_user, create_users, update_user');
  });

  it('is not a viewer outside the `admins` group', async () => {
    const seen = await seenBy('ws-viewer', 'users', FIXTURE_WS);
    expect(seen.options).toStrictEqual({ isAdmin: false, deploymentAdmin: false });
    expect(seen.prompt).toContain('The user is not an administrator; admin-only actions are not available to them.');
  });

  it('is the `admins` group when the request names no workspace, as before', async () => {
    expect((await seenBy('anyone', 'admins', undefined)).options).toStrictEqual({ isAdmin: true, deploymentAdmin: true });
    expect((await seenBy('anyone', 'users', undefined)).options).toStrictEqual({ isAdmin: false, deploymentAdmin: false });
  });

  it('is nobody in a named workspace when no membership can be read (no session table), whatever the groups', async () => {
    const seen = await seenBy('ws-admin', 'admins', FIXTURE_WS, false);
    expect(seen.options).toStrictEqual({ isAdmin: false, deploymentAdmin: true });
  });
});
