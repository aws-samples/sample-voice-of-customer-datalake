/**
 * A run's conversation inside a workspace (workspace-member.ts): saved in the caller's own partition there, only
 * when they are a member; LOCKSTEP with lambda/shared/workspace.py and lambda/shared/conversations.py.
 */
import { describe, it, expect } from 'vitest';
import { GetCommand } from '@aws-sdk/lib-dynamodb';
import { runAssistant } from '../runtime/run.js';
import { parseLambdaEvent } from '../runtime/event.js';
import { lambdaEvent, recordingEmitter, runBody } from '../runtime/__fixtures__/fakes.js';
import { harness, silenceConsole, types } from '../runtime/__fixtures__/harness.js';
import { callerPartition, cancelKey, sessionKey } from './record.js';
import { createDynamoSessionStore, type SessionStore } from './store.js';
import {
  WORKSPACE_NOT_FOUND, WorkspaceNotFoundError, createWorkspaceMembership, resolveSessionOwner,
  type SessionOwner, type WorkspaceMembership,
} from './workspace-member.js';

silenceConsole();

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
/** A well-formed id no workspace has. */
const UNKNOWN_WS = 'ws_01JCJNPR0000000000000000J9';
const member = (...members: string[]): WorkspaceMembership => ({
  isMember: (ws, sub) => Promise.resolve(ws === WS && members.includes(sub)),
  isActive: (ws) => Promise.resolve(ws === WS),
});

describe('the session owner', () => {
  it('is the caller alone when the request names no workspace', async () => {
    await expect(resolveSessionOwner(member(), { sub: 'sub-a' })).resolves.toStrictEqual({ sub: 'sub-a' });
  });

  // M3-2's review: a header that is there but blank names no workspace and is not the deployment's either; it is
  // refused (lambda/shared/workspace.py `_workspace_id`'s 400), never saved in the caller's own partition.
  it.each(['', '  '])('refuses a blank header %j with the 400 the APIs answer', async (blank) => {
    await expect(resolveSessionOwner(member('sub-a'), { sub: 'sub-a', 'voc:workspace': blank }))
      .rejects.toMatchObject({ statusCode: 400, message: 'The X-Workspace-Id header is required' });
  });

  it('is the caller inside the workspace they are a member of (the header trimmed)', async () => {
    await expect(resolveSessionOwner(member('sub-a'), { sub: 'sub-a', 'voc:workspace': ` ${WS} ` }))
      .resolves.toStrictEqual({ sub: 'sub-a', workspace: WS });
  });

  it('is no owner for an entered platform admin who is not a member: the run saves nothing', async () => {
    await expect(resolveSessionOwner(member(), { sub: 'sub-a', 'voc:workspace': WS, 'cognito:groups': '[platform-admins, users]' }))
      .resolves.toBeUndefined();
  });

  // 7.614.00: as the chat list (api/chat_handler.py), an entered platform admin answers only in a live workspace.
  it.each([
    ['a deleted or unknown workspace', member()],
    ['a membership that cannot say', { isMember: () => Promise.resolve(false) }],
  ])('is the one 404 for an entered platform admin and %s', async (_case, membership: WorkspaceMembership) => {
    const admin = { sub: 'sub-a', 'voc:workspace': UNKNOWN_WS, 'cognito:groups': '[platform-admins]' };
    await expect(resolveSessionOwner(membership, admin)).rejects.toBeInstanceOf(WorkspaceNotFoundError);
  });

  it.each([
    ['a non-member', member('sub-b'), 'sub-a', WS],
    ['a malformed id', member('sub-a'), 'sub-a', 'ws_nope'],
    ['a service subject', member('mcp:tok_1'), 'mcp:tok_1', WS],
    ['no membership table', undefined, 'sub-a', WS],
  ])('is the one 404 for %s', async (_name, membership, sub, ws) => {
    const refused = resolveSessionOwner(membership, { sub, 'voc:workspace': ws });
    await expect(refused).rejects.toBeInstanceOf(WorkspaceNotFoundError);
    await expect(refused).rejects.toMatchObject({ message: WORKSPACE_NOT_FOUND, statusCode: 404 });
  });
});

describe('the membership read', () => {
  function table(rows: Record<string, Record<string, unknown>>) {
    return {
      client: {
        send(command: GetCommand) {
          const { pk, sk } = command.input.Key as { pk: string; sk: string };
          expect(command.input.ConsistentRead).toBe(true);
          // The role's GetItem refuses a read that names no attributes (7.14.00): each read names exactly its own,
          // never secret_status (dropped by the resolver in 7.12.00) nor a member's email.
          const named = Object.values(command.input.ExpressionAttributeNames ?? {});
          expect(named).toStrictEqual(sk === 'META' ? ['pk', 'sk', 'status'] : ['pk', 'sk', 'role']);
          expect(command.input.ProjectionExpression).toBe(Object.keys(command.input.ExpressionAttributeNames ?? {}).join(', '));
          const item = rows[`${pk}/${sk}`];
          return Promise.resolve(item === undefined ? {} : { Item: item });
        },
      },
    };
  }

  it('needs a known role and an active workspace', async () => {
    const rows = {
      [`WS#${WS}/MEMBER#sub-a`]: { role: 'viewer' }, [`WS#${WS}/MEMBER#sub-x`]: { role: 'owner' },
      [`WS#${WS}/META`]: { status: 'active' },
    };
    const { client } = table(rows);
    const membership = createWorkspaceMembership(client, 'workspaces');
    await expect(membership.isMember(WS, 'sub-a')).resolves.toBe(true);
    await expect(membership.isMember(WS, 'sub-x')).resolves.toBe(false);
    await expect(membership.isMember(WS, 'sub-none')).resolves.toBe(false);
    const deleting = createWorkspaceMembership(table({ ...rows, [`WS#${WS}/META`]: { status: 'deleting' } }).client, 'workspaces');
    await expect(deleting.isMember(WS, 'sub-a')).resolves.toBe(false);
  });

  it('says a workspace is active from its META alone, never a member row (7.614.00)', async () => {
    const live = createWorkspaceMembership(table({ [`WS#${WS}/META`]: { status: 'active' } }).client, 'workspaces');
    const deleting = createWorkspaceMembership(table({ [`WS#${WS}/META`]: { status: 'deleting' } }).client,
      'workspaces');
    expect(await Promise.all([live.isActive?.(WS), deleting.isActive?.(WS), live.isActive?.(UNKNOWN_WS)]))
      .toStrictEqual([true, false, false]);
  });

  it('reads fresh every time: a membership added or removed a moment ago counts at once', async () => {
    const rows: Record<string, Record<string, unknown>> = { [`WS#${WS}/META`]: { status: 'active' } };
    const membership = createWorkspaceMembership(table(rows).client, 'workspaces');
    await expect(membership.isMember(WS, 'sub-a')).resolves.toBe(false);
    rows[`WS#${WS}/MEMBER#sub-a`] = { role: 'editor' };
    await expect(membership.isMember(WS, 'sub-a')).resolves.toBe(true);
    Reflect.deleteProperty(rows, `WS#${WS}/MEMBER#sub-a`);
    await expect(membership.isMember(WS, 'sub-a')).resolves.toBe(false);
  });
});

describe('the keys', () => {
  const owner: SessionOwner = { sub: 'sub-a', workspace: WS };

  it("are the caller's partition inside the workspace, the same as chat_handler.py's", () => {
    expect(callerPartition({ sub: 'sub-a' })).toBe('USER#sub-a');
    expect(callerPartition(owner)).toBe(`WS#${WS}#USER#sub-a`);
    expect(sessionKey(owner, 't1')).toStrictEqual({ pk: `WS#${WS}#USER#sub-a`, sk: 'CONV#t1' });
    expect(cancelKey(owner, 't1')).toStrictEqual({ pk: `WS#${WS}#USER#sub-a`, sk: 'RUNCANCEL#t1' });
  });

  it("a put outside the owner's partition is refused before it is sent", async () => {
    const sent: unknown[] = [];
    const store = createDynamoSessionStore({ send: (command) => { sent.push(command); return Promise.resolve({}); } }, 'conversations');
    await expect(store.put(owner, { pk: 'USER#sub-a', sk: 'CONV#t1' }, 1)).rejects.toThrow(/partition/);
    await expect(store.put({ sub: 'sub-a' }, { pk: `WS#${WS}#USER#sub-a`, sk: 'CONV#t1' }, 1)).rejects.toThrow(/partition/);
    expect(sent).toHaveLength(0);
  });
});

describe('a run inside a workspace', () => {
  function recordingStore(): SessionStore & { loads: SessionOwner[]; puts: string[] } {
    const loads: SessionOwner[] = [];
    const puts: string[] = [];
    return {
      loads, puts,
      load: (owner) => { loads.push(owner); return Promise.resolve(null); },
      cancelRequested: () => Promise.resolve(false),
      put: (_owner, item) => { puts.push(String(item.pk)); return Promise.resolve('written'); },
    };
  }

  async function run(store: SessionStore, membership: WorkspaceMembership | undefined, ws: string,
    claims?: Record<string, string>) {
    const { emitter, events } = recordingEmitter();
    const event = lambdaEvent(runBody(), claims);
    event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': ws };
    const deps = { ...harness([{ text: 'Mostly happy.' }]).deps, sessions: { store, nowMs: () => 0, ...(membership ? { membership } : {}) } };
    const { persisted } = await runAssistant(parseLambdaEvent(event), emitter, deps);
    await persisted;
    return events;
  }

  it("saves a member's conversation in their partition there", async () => {
    const store = recordingStore();
    await run(store, member('user-sub-1'), WS);
    expect(store.loads).toStrictEqual([{ sub: 'user-sub-1', workspace: WS }]);
    expect(new Set(store.puts)).toStrictEqual(new Set([`WS#${WS}#USER#user-sub-1`]));
  });

  it('answers an entered platform admin who is not a member, and reads or saves no session row', async () => {
    const store = recordingStore();
    const events = await run(store, member(), WS, { sub: 'user-sub-1', 'cognito:groups': '[platform-admins, users]' });
    expect(types(events).at(-1)).toBe('RUN_FINISHED');
    expect([store.loads, store.puts]).toStrictEqual([[], []]);
  });

  it('ends with the generic run error, and no session row, when the membership cannot be read', async () => {
    const store = recordingStore();
    const failing: WorkspaceMembership = { isMember: () => Promise.reject(new Error('ProvisionedThroughputExceededException: arn:aws:dynamodb:table/workspaces')) };
    const events = await run(store, failing, WS);
    expect(types(events).at(-1)).toBe('RUN_ERROR');
    expect(JSON.stringify(events.at(-1))).not.toMatch(/dynamodb|workspaces|Throughput/);
    expect([store.loads, store.puts]).toStrictEqual([[], []]);
  });

  it('ends with the one 404 for a workspace the caller is not a member of, before any session row', async () => {
    const store = recordingStore();
    const events = await run(store, member('someone-else'), WS);
    expect(types(events).at(-1)).toBe('RUN_ERROR');
    expect(events.at(-1)).toMatchObject({ message: WORKSPACE_NOT_FOUND });
    expect([store.loads, store.puts]).toStrictEqual([[], []]);
  });
});
