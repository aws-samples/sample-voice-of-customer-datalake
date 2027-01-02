/**
 * The engineering agents' run-time scope rows (8.00.00, engineering-run-scopes.ts; lambda/shared/
 * engineering_run_scopes.py): who may write, read and delete a run's routing row (`RUN_SCOPE#<run>`) and the registry
 * of the scopes with active runs (`RUN_SCOPES`), and the token function's read of a GitHub App's `removed` mark in
 * every workspace's connections. Each statement held to those partitions alone.
 */
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { coreStatementsOfRole } from '../test-support/core-held-policies';
import { functionIds, processingSynths } from '../test-support/engineering-template';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { byCodeUnit } from '../utils/compare';

const template = processingSynths({ on: { engineeringAgents: true } });

const StatementSchema = z.looseObject({
  Sid: z.string().optional(), Effect: z.string(), Action: z.union([z.string(), z.array(z.string())]),
  Resource: z.unknown(), Condition: z.unknown().optional(),
});
const PolicySchema = z.looseObject({ Properties: z.looseObject({
  PolicyDocument: z.looseObject({ Statement: z.array(StatementSchema) }),
}) });

/** Every statement of the policies (inline and managed) attached to the role whose logical id holds `roleId`, its
 *  VocCoreStack writes policy's too (8.00.00, stream A5: engineering-core-writes.ts). */
function statementsOf(synthesized: Template, roleId: string): z.infer<typeof StatementSchema>[] {
  const attached = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(roleId) }]) } };
  return [...Object.values(synthesized.findResources('AWS::IAM::Policy', attached)),
    ...Object.values(synthesized.findResources('AWS::IAM::ManagedPolicy', attached))]
    .flatMap((policy) => PolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .concat(coreStatementsOfRole(synthesized, roleId).map((statement) => StatementSchema.parse(statement)));
}

/** `[actions, partitions]` of each Allow of `roleId` whose LeadingKeys name a run-scope partition. */
function runScopeGrants(roleId: string): [string[], string[]][] {
  return statementsOf(template('on'), roleId)
    .filter((statement) => statement.Effect === 'Allow' && /RUN_SCOPE/.test(JSON.stringify(statement.Condition ?? {})))
    .map((statement) => {
      const keys = z.object({ 'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) })
        .parse(statement.Condition)['ForAllValues:StringLike']['dynamodb:LeadingKeys'];
      return [[statement.Action].flat().sort(byCodeUnit), keys];
    });
}

describe('the engineering runs\' scope rows (8.00.00)', () => {
  it('lets the start put a run\'s routing row and registry row, create-only, nothing more', () => {
    expect(runScopeGrants('EngineeringStartRole')).toStrictEqual([[['dynamodb:PutItem'], ['RUN_SCOPE#*', 'RUN_SCOPES']]]);
  });

  it('lets the runtime put and read them, and Query and delete in the registry alone (its one delete statement)', () => {
    expect(runScopeGrants('EngineeringSupervisorRole').sort((a, b) => byCodeUnit(a[0].join(), b[0].join())))
      .toStrictEqual([
        // A run's list row under each scope an engineering grant names (lib/utils/engineering-partitions.ts: the
        // deployment's `default` and one workspace id, never `WS#*#RUNS`).
        [['dynamodb:DeleteItem'], ['WS#default#RUNS', `WS#${ONE_WORKSPACE}#RUNS`, 'RUN_SCOPES']],
        [['dynamodb:GetItem', 'dynamodb:PutItem'], ['RUN_SCOPE#*', 'RUN_SCOPES']],
        [['dynamodb:Query'], ['RUN_SCOPES']],
      ]);
  });

  it('lets the broker read a run\'s routing row alone', () => {
    expect(runScopeGrants('EngineeringBrokerRole')).toStrictEqual([[['dynamodb:GetItem'], ['RUN_SCOPE#*']]]);
  });

  it('lets the board, the report builder and the router read a routing row through their table-wide grant', () => {
    for (const role of ['EngineeringBusBoardRole', 'EngineeringBusReportsRole', 'EngineeringBusRouterRole']) {
      const tableWide = statementsOf(template('on'), role).filter((statement) => statement.Effect === 'Allow'
        && [statement.Action].flat().includes('dynamodb:GetItem') && statement.Condition === undefined
        && /Engineering/.test(JSON.stringify(statement.Resource)));
      expect(tableWide.length, role).toBeGreaterThan(0);
    }
  });

  it('gives no run-scope row to a role that holds no table-wide grant of its own: the delivery, the agents', () => {
    for (const role of ['EngineeringDeliveryRole', 'EngineeringAgentFixerRole']) {
      expect(runScopeGrants(role)).toStrictEqual([]);
    }
  });
});

describe('the GitHub Apps\' token function and a workspace\'s App (8.00.00)', () => {
  it('reads an App\'s removed mark in the deployment\'s and every workspace\'s connections, projected, nothing else', () => {
    const reads = statementsOf(template('on'), 'EngineeringAppTokensRole')
      .filter((statement) => [statement.Action].flat().some((action) => action.startsWith('dynamodb:')));
    expect(reads).toStrictEqual([expect.objectContaining({
      Sid: 'GitHubAppRemovedMarks', Effect: 'Allow', Action: 'dynamodb:GetItem',
      Condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['CONNECTIONS#default', `CONNECTIONS#${ONE_WORKSPACE}`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'removed'] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' },
      },
    })]);
    expect(JSON.stringify(reads[0]?.Resource)).toMatch(/Agents/);
  });

  it('is told voc-agents\' name', () => {
    const ids = functionIds(template('on'), 'voc-engineering-app-tokens');
    expect(ids).toHaveLength(1);
    const tokens = template('on').findResources('AWS::Lambda::Function')[ids[0] ?? ''];
    expect(JSON.stringify(tokens?.Properties?.Environment)).toContain('ENGINEERING_CONNECTIONS_TABLE');
  });
});
