/**
 * -c migrationDefault (lib/utils/migration-default.ts): the migration's default's id for the erasure before M3's step 7
 * (3g3-c Option A's rest, slice 2b). A workspace id or nothing, never beside the cut-over's flag.
 */
import * as cdk from 'aws-cdk-lib';
import { describe, expect, it } from 'vitest';

import { MIGRATION_DEFAULT_CONTEXT_KEY, migrationDefaultEnvironment, migrationDefaultOf } from './migration-default';

const DEFAULT_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const scopeIn = (context: Record<string, unknown>) => new cdk.Stack(new cdk.App({ context }), 'S');

describe('-c migrationDefault', () => {
  it('is nothing without the flag', () => {
    expect(migrationDefaultOf(scopeIn({}))).toBeUndefined();
    expect(migrationDefaultOf(scopeIn({ [MIGRATION_DEFAULT_CONTEXT_KEY]: '' }))).toBeUndefined();
  });

  it("names default's id, for voc-retention's variable", () => {
    expect(migrationDefaultOf(scopeIn({ migrationDefault: DEFAULT_ID }))).toBe(DEFAULT_ID);
    // The variable written out rather than imported (the oracle; LOCKSTEP with engineering_lineage.py).
    expect(migrationDefaultEnvironment(scopeIn({ migrationDefault: DEFAULT_ID }), true))
      .toStrictEqual({ MIGRATION_DEFAULT_WORKSPACE: DEFAULT_ID });
    expect(migrationDefaultEnvironment(scopeIn({}), true)).toStrictEqual({});
  });

  it('sets no variable without the engineering agents, and still checks the flag', () => {
    expect(migrationDefaultEnvironment(scopeIn({ migrationDefault: DEFAULT_ID }), false)).toStrictEqual({});
    expect(() => migrationDefaultEnvironment(scopeIn({ migrationDefault: 'default' }), false))
      .toThrow(/Invalid -c migrationDefault/);
  });

  it.each(['default', 'ws_short', DEFAULT_ID.toLowerCase(), 7])('refuses %s, which is no workspace id', (value) => {
    expect(() => migrationDefaultOf(scopeIn({ migrationDefault: value }))).toThrow(/Invalid -c migrationDefault/);
  });

  it("refuses -c engineeringWorkspace beside it: the step 7 deploy's flag takes its place", () => {
    expect(() => migrationDefaultOf(scopeIn({ migrationDefault: DEFAULT_ID, engineeringWorkspace: DEFAULT_ID })))
      .toThrow(/drop -c migrationDefault/);
  });
});
