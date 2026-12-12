/**
 * The sharing rule after the move into default (the route split, slice D), as the server's
 * (lambda/shared/project_request_scope.py `is_moved_default`, `shared_refused`, `_refusal_sentence`): the moved default
 * no longer shares, a workspace that only took the slug `default` does once moved, and the refusal's sentence points
 * to default or asks an administrator.
 */
import { describe, expect, it } from 'vitest';

import type { MoveState } from '../runtime/deployment-freeze.js';
import {
  createWorkspaceSharing, isMovedDefault, refusalSentence, SHARED_IN_EVERY_WORKSPACE_MOVED,
  SHARED_MOVED_ASK_ADMINISTRATOR, SHARED_SENTENCES, SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_MOVED, sharedRefused,
} from './workspace-sharing.js';

const DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const SQUATTER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';
const OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA';
const MOVED: MoveState = { frozen: false, moved: true, marked: DEFAULT };
const MALFORMED: MoveState = { frozen: false, moved: true, marked: undefined };
const BEFORE: MoveState = { frozen: false, moved: false, marked: undefined };
const UNKNOWN: MoveState = { frozen: false, moved: undefined, marked: undefined };
const FROZEN: MoveState = { frozen: true, moved: false, marked: DEFAULT };

describe('isMovedDefault', () => {
  it.each([
    ['the mark’s workspace slugged default', 'default', DEFAULT, MOVED, true],
    ['a workspace that took the slug', 'default', SQUATTER, MOVED, false],
    ['the mark’s workspace with another slug', 'acme', DEFAULT, MOVED, false],
    ['a malformed mark', 'default', DEFAULT, MALFORMED, false],
    ['before the move', 'default', DEFAULT, BEFORE, false],
    ['a move that cannot be told', 'default', DEFAULT, UNKNOWN, false],
    ['under the freeze', 'default', DEFAULT, FROZEN, false],
    ['no state', 'default', DEFAULT, undefined, false],
  ])('%s', (_name, slug, workspace, state, expected) => {
    expect(isMovedDefault(slug, workspace, state)).toBe(expected);
  });
});

describe('sharedRefused, the switch off and on', () => {
  it.each([
    // [slug, workspace, state, switch off, switch on]
    ['another workspace, before the move', 'acme', OTHER, BEFORE, true, true],
    ['another workspace, after it', 'acme', OTHER, MOVED, true, true],
    ['default before the move', 'default', DEFAULT, BEFORE, false, true],
    ['the moved default', 'default', DEFAULT, MOVED, false, false],
    ['a workspace that took the slug, once moved', 'default', SQUATTER, MOVED, true, true],
    ['default under a malformed mark', 'default', DEFAULT, MALFORMED, true, true],
    ['default when the move cannot be told', 'default', DEFAULT, UNKNOWN, false, true],
    ['default with no state', 'default', DEFAULT, undefined, false, true],
  ])('%s', (_name, slug, workspace, state, off, on) => {
    expect([sharedRefused(slug, workspace, state, false, false), sharedRefused(slug, workspace, state, false, true)])
      .toStrictEqual([off, on]);
  });

  it('refuses nothing once the stores are split', () => {
    expect(sharedRefused('acme', OTHER, MOVED, true, false)).toBe(false);
  });
});

describe('refusalSentence', () => {
  it.each([
    ['before the move, the switch off', 'acme', BEFORE, false, SHARED_UNTIL_SWITCHED],
    ['a move that cannot be told', 'acme', UNKNOWN, false, SHARED_UNTIL_SWITCHED],
    ['once moved, another workspace, the switch off', 'acme', MOVED, false, SHARED_UNTIL_SWITCHED_MOVED],
    ['once moved, another workspace, the switch on', 'acme', MOVED, true, SHARED_IN_EVERY_WORKSPACE_MOVED],
    ['once moved, a workspace slugged default', 'default', MOVED, true, SHARED_MOVED_ASK_ADMINISTRATOR],
    ['a malformed mark', 'acme', MALFORMED, false, SHARED_MOVED_ASK_ADMINISTRATOR],
  ])('%s', (_name, slug, state, projects, expected) => {
    expect(refusalSentence(slug, state, projects)).toBe(expected);
  });

  it('knows every sentence the server refuses by, the moved ones word for word', () => {
    expect([SHARED_UNTIL_SWITCHED_MOVED, SHARED_IN_EVERY_WORKSPACE_MOVED, SHARED_MOVED_ASK_ADMINISTRATOR]).toStrictEqual([
      'Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the '
        + 'default workspace.',
      'People and agents are shared across the deployment until workspaces are switched on: do this in the default '
        + 'workspace.',
      "People and agents can't be changed in this workspace until the deployment's move into the default workspace is "
        + 'finished: ask your administrator.',
    ]);
    expect(new Set(SHARED_SENTENCES).size).toBe(5);
  });
});

describe('createWorkspaceSharing, told the move', () => {
  const client = (slugs: Record<string, string>) => ({
    send: (command: { input: { Key?: { pk?: string } } }) => {
      const workspace = (command.input.Key?.pk ?? '').replace('WS#', '');
      const slug = slugs[workspace];
      return Promise.resolve(slug === undefined ? {} : { Item: { pk: `WS#${workspace}`, sk: 'META', slug } });
    },
  });
  const slugs = { [DEFAULT]: 'default', [SQUATTER]: 'default', [OTHER]: 'acme' };

  it('answers none for the moved default, and the moved sentences elsewhere', async () => {
    const sharing = createWorkspaceSharing(client(slugs), 'voc-workspaces', false, () => Promise.resolve(MOVED));
    expect([await sharing.refusalIn(DEFAULT), await sharing.refusalIn(SQUATTER), await sharing.refusalIn(OTHER)])
      .toStrictEqual([undefined, SHARED_MOVED_ASK_ADMINISTRATOR, SHARED_UNTIL_SWITCHED_MOVED]);
    expect([await sharing.sharesDeployment(DEFAULT), await sharing.sharesDeployment(OTHER)]).toStrictEqual([false, true]);
  });

  it('answers as before the move when it is not told one', async () => {
    const sharing = createWorkspaceSharing(client(slugs), 'voc-workspaces', false);
    expect([await sharing.refusalIn(DEFAULT), await sharing.refusalIn(OTHER)])
      .toStrictEqual([undefined, SHARED_UNTIL_SWITCHED]);
  });
});
