import { describe, expect, it, vi } from 'vitest';
import { AssistantToolError } from './errors.js';
import { NOT_A_MEMBER_TO_READ, lazyReadScope, readScopeForOwner, readWorkspaceOf, verifyReadScope } from './read-scope.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';

function membership(members: Record<string, boolean>) {
  return {
    isMember: vi.fn((workspace: string, sub: string) => Promise.resolve(members[`${workspace}/${sub}`] === true)),
    isActive: () => Promise.resolve(true),
  };
}

describe('verifyReadScope (a plan step\'s check at its start)', () => {
  it('is the deployment when no workspace is named, and asks nobody', async () => {
    const check = membership({});
    await expect(verifyReadScope(check, { sub: 'sub-a' })).resolves.toStrictEqual({ kind: 'deployment' });
    await expect(verifyReadScope(check, { sub: 'sub-a', 'voc:workspace': '  ' })).resolves.toStrictEqual({ kind: 'deployment' });
    expect(check.isMember).not.toHaveBeenCalled();
  });

  it('is the workspace for a member', async () => {
    await expect(verifyReadScope(membership({ [`${WS}/sub-a`]: true }), { sub: 'sub-a', 'voc:workspace': ` ${WS} ` }))
      .resolves.toStrictEqual({ kind: 'workspace', workspace: WS });
  });

  it.each([
    ['a non-member', 'sub-b', WS, {}],
    ['a platform admin who is not a member', 'sub-b', WS, { 'cognito:groups': '[platform-admins]' }],
    ['a service subject, even with a member row', 'agent:x', WS, {}],
    ['a malformed workspace id', 'sub-b', 'ws_short', {}],
  ])('refuses %s', async (_name, sub, ws, extra) => {
    const check = membership({ [`${WS}/agent:x`]: true });
    await expect(verifyReadScope(check, { sub, 'voc:workspace': ws, ...extra })).resolves.toStrictEqual({ kind: 'refused' });
  });

  it('refuses a named workspace when there is no membership table to check it against', async () => {
    await expect(verifyReadScope(undefined, { sub: 'sub-b', 'voc:workspace': WS })).resolves.toStrictEqual({ kind: 'refused' });
  });
});

describe('readScopeForOwner (the chat: the session owner the run already resolved)', () => {
  it('is the owner\'s workspace, the deployment without one, and refused when a named workspace has no owner', () => {
    expect(readScopeForOwner({ sub: 's', 'voc:workspace': WS }, { sub: 's', workspace: WS })).toStrictEqual({ kind: 'workspace', workspace: WS });
    expect(readScopeForOwner({ sub: 's' }, { sub: 's' })).toStrictEqual({ kind: 'deployment' });
    expect(readScopeForOwner({ sub: 's' }, undefined)).toStrictEqual({ kind: 'deployment' });
    // A platform admin who is not a member, or no session table: nothing verified the named workspace.
    expect(readScopeForOwner({ sub: 's', 'voc:workspace': WS }, undefined)).toStrictEqual({ kind: 'refused' });
  });
});

describe('readWorkspaceOf (what a read tool uses)', () => {
  it('answers the verified workspace or undefined for the deployment', async () => {
    await expect(readWorkspaceOf({ claims: { sub: 's' }, readScope: { kind: 'workspace', workspace: WS } })).resolves.toBe(WS);
    await expect(readWorkspaceOf({ claims: { sub: 's' }, readScope: { kind: 'deployment' } })).resolves.toBeUndefined();
  });

  it('refuses, never the deployment\'s keys, when the workspace was named but not verified', async () => {
    const refused = readWorkspaceOf({ claims: { sub: 's' }, readScope: { kind: 'refused' } });
    await expect(refused).rejects.toBeInstanceOf(AssistantToolError);
    await expect(refused).rejects.toThrow(NOT_A_MEMBER_TO_READ);
  });

  it('fails closed with no scope set: refused when the claims name a workspace, the deployment otherwise', async () => {
    await expect(readWorkspaceOf({ claims: { sub: 's', 'voc:workspace': WS } })).rejects.toThrow(NOT_A_MEMBER_TO_READ);
    await expect(readWorkspaceOf({ claims: { sub: 's' } })).resolves.toBeUndefined();
  });
});

describe('lazyReadScope (a plan step\'s, checked when a read tool first asks)', () => {
  it('asks nobody until a tool asks, then once for the step', async () => {
    const check = membership({ [`${WS}/sub-a`]: true });
    const lazy = lazyReadScope(check, { sub: 'sub-a', 'voc:workspace': WS });
    expect(check.isMember).not.toHaveBeenCalled();
    await expect(readWorkspaceOf({ claims: { sub: 'sub-a', 'voc:workspace': WS }, readScope: lazy })).resolves.toBe(WS);
    await expect(readWorkspaceOf({ claims: { sub: 'sub-a', 'voc:workspace': WS }, readScope: lazy })).resolves.toBe(WS);
    expect(check.isMember).toHaveBeenCalledTimes(1);
  });

  it('refuses a non-member when a tool asks', async () => {
    const lazy = lazyReadScope(membership({}), { sub: 'sub-b', 'voc:workspace': WS });
    await expect(readWorkspaceOf({ claims: { sub: 'sub-b', 'voc:workspace': WS }, readScope: lazy })).rejects.toThrow(NOT_A_MEMBER_TO_READ);
  });
});
