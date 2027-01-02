/**
 * -c discardWorkspace (lib/utils/discard-workspace.ts): M4's discard of the migration's default with the engineering
 * agents on, its grants for default's one id. Read only with the hard delete, never beside the cut-over's flag.
 */
import * as cdk from 'aws-cdk-lib';
import { describe, expect, it } from 'vitest';

import { DISCARD_ENGINEERING_ENV, DISCARD_WORKSPACE_CONTEXT_KEY, discardWorkspaceOf } from './discard-workspace';

const DEFAULT_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const scopeIn = (context: Record<string, unknown>) => new cdk.Stack(new cdk.App({ context }), 'S');

describe('-c discardWorkspace', () => {
  it('is nothing without the flag', () => {
    expect(discardWorkspaceOf(scopeIn({ workspaceHardDelete: true }))).toBeUndefined();
    expect(discardWorkspaceOf(scopeIn({ workspaceHardDelete: true, [DISCARD_WORKSPACE_CONTEXT_KEY]: '' }))).toBeUndefined();
  });

  it('names default\'s id with the hard delete', () => {
    expect(discardWorkspaceOf(scopeIn({ workspaceHardDelete: true, discardWorkspace: DEFAULT_ID }))).toBe(DEFAULT_ID);
    expect(DISCARD_ENGINEERING_ENV).toBe('DISCARD_ENGINEERING_WORKSPACE');
  });

  it.each(['default', 'ws_short', DEFAULT_ID.toLowerCase(), 7])('refuses %s, which is no workspace id', (value) => {
    expect(() => discardWorkspaceOf(scopeIn({ workspaceHardDelete: true, discardWorkspace: value })))
      .toThrow(/Invalid -c discardWorkspace/);
  });

  it('refuses default\'s id lower-cased: a workspace id is upper-case', () => {
    expect(() => discardWorkspaceOf(scopeIn({ workspaceHardDelete: true, discardWorkspace: DEFAULT_ID.toLowerCase() })))
      .toThrow(/Invalid -c discardWorkspace/);
  });

  it('refuses -c engineeringWorkspace beside it: that is the cut-over\'s, after which there is no discard', () => {
    expect(() => discardWorkspaceOf(scopeIn({ workspaceHardDelete: true, discardWorkspace: DEFAULT_ID,
      engineeringWorkspace: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB' }))).toThrow(/drop one of them/);
  });

  it('refuses a deployment without the hard delete, which has no job to give it', () => {
    expect(() => discardWorkspaceOf(scopeIn({ workspaceHardDelete: false, discardWorkspace: DEFAULT_ID })))
      .toThrow(/workspaceHardDelete=true/);
  });
});
