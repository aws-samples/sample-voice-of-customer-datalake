/**
 * (8.00.00, stream A5) The supervisor's, the start function's and the board's voc-engineering writes moved, as they
 * were, into a VocCoreStack policy each (engineering-core-writes.ts), over the default app synth as it deploys:
 *
 * - each role's VocProcessingStack policies hold no voc-engineering put or update any more (the supervisor keeps its
 *   one delete of its registries' rows: no table delete lives in a managed policy);
 * - each writes policy is in VocCoreStack, holds the statements the role held before the move (the 8.00.00 base's,
 *   pinned here: Sid, actions and keys), and is attached to that role alone;
 * - no Deny in any policy of the role cancels a moved write on the partitions it names;
 * - (the runs' history rows) each role that records a run's changes may put a history row in the run's audit
 *   partition, and no role change or delete one, nor put one in another audit partition.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ONE_WORKSPACE, engineeringScoped } from '../test-support/iam-conditions';
import {
  allStatementsOf, corePoliciesOf, engineeringWrites, mayOnEngineering, processingStatementsOf, roleId,
} from '../test-support/engineering-writes-access';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { BOARD_WRITES_POLICY_ID, START_WRITES_POLICY_ID, SUPERVISOR_WRITES_POLICY_ID } from './engineering-core-writes';

const app = synthApp({});
afterAll(cleanupAssemblyDirs);

const SUPERVISOR = 'EngineeringRuntimeEngineeringSupervisorRole';
const START = 'EngineeringRuntimeEngineeringStartRole';
const BOARD = 'EngineeringBusBoardRole';
const ITEM = ['dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem'];

/** `[Sid, actions, LeadingKeys]` of a statement (`-` for no Sid, [] for no key condition). */
type Pinned = [string, string[], string[]];

/** What each role held before the move, as its grants wrote it (the 8.00.00 base's template). */
const MOVED: Record<string, { policy: string; statements: Pinned[] }> = {
  [SUPERVISOR]: { policy: SUPERVISOR_WRITES_POLICY_ID, statements: [
    ['-', ITEM, [...engineeringScoped('RUN#*'), ...engineeringScoped('RUNS')]],
    ['SpendLedger', ['dynamodb:UpdateItem'], engineeringScoped('SPEND#20??-??')],
    ['SandboxRecord', ['dynamodb:PutItem'], engineeringScoped('SANDBOX')],
    ['BudgetAlerts', ['dynamodb:GetItem', 'dynamodb:UpdateItem'], engineeringScoped('BUDGET#20??-??')],
    ['RunScopeRows', ['dynamodb:GetItem', 'dynamodb:PutItem'], ['RUN_SCOPE#*', 'RUN_SCOPES']],
    ['LearningLateReactions', ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query'], engineeringScoped('REACTFAIL#*')],
    ['RunsListRows', ['dynamodb:GetItem', 'dynamodb:UpdateItem'], engineeringScoped('RUNLIST#20??-??')],
    ['CrossRunRows', ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'], engineeringScoped('LEARN#*')],
  ] },
  [START]: { policy: START_WRITES_POLICY_ID, statements: [
    ['StartRunRows', ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
      [...engineeringScoped('RUN#*'), ...engineeringScoped('RUNS'), ...engineeringScoped('RUNLIST#20??-??')]],
    ['RunScopeRows', ['dynamodb:PutItem'], ['RUN_SCOPE#*', 'RUN_SCOPES']],
    ['StartBudgetHold', ['dynamodb:UpdateItem'], engineeringScoped('SPEND#20??-??')],
  ] },
  [BOARD]: { policy: BOARD_WRITES_POLICY_ID, statements: [['-', ITEM, []]] },
};

const AllowKeysSchema = z.object({ 'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) });

function pinned(statement: { Sid?: string; Action: string | string[]; Condition?: unknown }): Pinned {
  const keys = statement.Condition === undefined ? []
    : AllowKeysSchema.parse(statement.Condition)['ForAllValues:StringLike']['dynamodb:LeadingKeys'];
  return [statement.Sid ?? '-', [statement.Action].flat(), keys];
}

/** One key a pattern names (its `*` and `?` filled in). */
const sample = (pattern: string): string => pattern.replace(/\*/g, 'x1').replace(/\?/g, 'a');
/** Keys a table-wide write is meant to reach (the board's: a run's rows in the deployment's scope and a workspace's). */
const TABLE_WIDE_KEYS = ['WS#default#RUN#r1', `WS#${sample(ONE_WORKSPACE)}#RUN#r1`];

describe.each(Object.entries(MOVED))('%s', (role, { policy, statements }) => {
  const id = roleId(app, role);

  it('holds no voc-engineering put or update in VocProcessingStack any more', () => {
    const left = engineeringWrites(processingStatementsOf(app, id)).map(pinned);
    expect(left).toStrictEqual(role === SUPERVISOR
      ? [['-', ['dynamodb:DeleteItem'], [...engineeringScoped('RUNS'), 'RUN_SCOPES']]] : []);
  }, SYNTH_TIMEOUT_MS);

  it('holds the statements it had, unchanged, in its VocCoreStack writes policy, attached to it alone', () => {
    const held = [...corePoliciesOf(app, id)].filter(([logicalId]) => logicalId.startsWith(policy));
    expect(held).toHaveLength(1);
    // (the runs' history rows' grant is new in the same release, pinned below)
    const allows = (held[0]?.[1] ?? []).filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'
      && statement.Sid !== 'RunHistory');
    expect(allows.map(pinned)).toStrictEqual(statements);
    const others = Object.keys(MOVED).filter((other) => other !== role)
      .flatMap((other) => [...corePoliciesOf(app, roleId(app, other)).keys()]);
    expect(others.filter((logicalId) => logicalId.startsWith(policy))).toStrictEqual([]);
    expect(Object.keys(app.template('VocProcessingStack').Resources ?? {})
      .filter((logicalId) => logicalId.startsWith(policy))).toStrictEqual([]);
  });

  it('is denied none of them by any policy it holds', () => {
    const every = allStatementsOf(app, id);
    const refused = statements.flatMap(([sid, actions, keys]) => (keys.length === 0 ? TABLE_WIDE_KEYS : keys.map(sample))
      .flatMap((key) => actions.filter((action) => !mayOnEngineering(every, action, key))
        .map((action) => `${sid} ${action} ${key}`)));
    expect(refused).toStrictEqual([]);
  });
});

/** A run's audit partition's key under the deployment's scope and a workspace's, and another audit partition's. */
const HISTORY_KEYS = ['WS#default#AUDIT#engineering#run#r1', `WS#${sample(ONE_WORKSPACE)}#AUDIT#engineering#run#r1`];
const OTHER_AUDIT_KEYS = ['WS#default#AUDIT#hostwrite#WRITES#r1', `WS#${sample(ONE_WORKSPACE)}#AUDIT#engineering#skill#c1`,
  'AUDIT#delete'];
const WRITERS = [SUPERVISOR, START, BOARD, 'EngineeringRuntimeEngineeringDeliveryRole'];

describe.each(WRITERS)('the runs\' history rows (8.00.00, stream A5): %s', (role) => {
  const every = () => allStatementsOf(app, roleId(app, role));

  it('may put a run\'s history row in its audit partition, in the deployment\'s scope and a workspace\'s', () => {
    expect(HISTORY_KEYS.filter((key) => !mayOnEngineering(every(), 'dynamodb:PutItem', key))).toStrictEqual([]);
  });

  it('may never change or delete one, nor put a row in another audit partition', () => {
    const allowed = [...HISTORY_KEYS.flatMap((key) => ['dynamodb:UpdateItem', 'dynamodb:DeleteItem',
      'dynamodb:BatchWriteItem'].map((action) => [action, key])),
    ...OTHER_AUDIT_KEYS.map((key) => ['dynamodb:PutItem', key])]
      .filter(([action = '', key = '']) => mayOnEngineering(every(), action, key));
    expect(allowed).toStrictEqual([]);
  });
});

it('grants the supervisor and the start function the put in their writes policies, the supervisor Learn\'s read too', () => {
  const runHistory = (role: string) => [...corePoliciesOf(app, roleId(app, role)).values()].flat()
    .filter((statement) => statement.Sid === 'RunHistory').map(pinned);
  const partitions = engineeringScoped('AUDIT#engineering#run#*');
  expect([runHistory(SUPERVISOR), runHistory(START)]).toStrictEqual([
    [['RunHistory', ['dynamodb:PutItem', 'dynamodb:Query'], partitions]],
    [['RunHistory', ['dynamodb:PutItem'], partitions]]]);
});
