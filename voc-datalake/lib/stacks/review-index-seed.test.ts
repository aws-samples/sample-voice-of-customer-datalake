/**
 * A born deployment's review-date index mark (8.00.00; review-index-seed.ts, in VocCoreStack): on every deployment
 * (the default synth and the switched one) one custom resource writing voc-aggregates' `REVIEW_INDEX` / `MARK` with
 * `all_scopes`, told born by voc-feedback's age; its Python handler inline (the shared
 * lambda/custom_resources/born_mark.py; test_born_mark.py runs it), its role held to its own stack's DescribeStacks,
 * voc-feedback's DescribeTable, PutItem in `REVIEW_INDEX` only with the aggregates key's actions, and the audit-row
 * guard's non-writer Deny. The names are spelled here, not imported, so on a build without the seed each case fails at
 * its own assertion.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import type { IamStatement } from '../test-support/iam-statements';
import {
  aggregatesTableId, allowedSeedActions, CREATION_SEED_ACTIONS, expectAggregatesKeyOnly, expectNonWriterAuditDeny,
  expectOneMarkSeed, inlineFunctions, policyStatements, repoFile,
} from '../test-support/inline-seed';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const SEED_TYPE = 'Custom::ReviewIndexBorn';
const SEED_PREFIX = 'ReviewIndexSeedLambda';
const MARK_PARTITION = 'REVIEW_INDEX';
const MARK_SORT = 'MARK';
const ALL_SCOPES = 'all_scopes';

let core: Template;
let switched: Template;
beforeAll(() => {
  core = synthCoreTemplate();
  switched = synthCoreTemplate({ workspacesNative: 'true' }, undefined, { workspacesNative: true });
}, SYNTH_TIMEOUT_MS * 2);

/** voc-feedback's logical id. */
function feedbackTableId(template: Template): string {
  const ids = Object.keys(template.findResources('AWS::DynamoDB::Table')).filter((id) => id.startsWith('FeedbackTable'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

const seedStatements = (): IamStatement[] => policyStatements(core, SEED_PREFIX);
const actionsOf = (statement: IamStatement): string[] => [statement.Action].flat();
const allows = () => seedStatements().filter((statement) => statement.Effect === 'Allow');
const allowing = (action: string) => allows().filter((statement) => actionsOf(statement).includes(action));

describe("a born deployment's review-date index mark (8.00.00: written at its creation, never on an update)", () => {
  it.each([['the default synth', () => core], ['the switched synth', () => switched]])(
    'is one resource of the core stack in %s, writing the deployment mark with all_scopes, told by voc-feedback',
    (_label, template) => {
      expectOneMarkSeed(template(), SEED_TYPE, aggregatesTableId(template()), {
        markPk: MARK_PARTITION, markSk: MARK_SORT, flags: [ALL_SCOPES], dataTableId: feedbackTableId(template()),
      });
    },
  );

  it('runs the shared Python handler inline, within the inline ceiling', () => {
    const source = repoFile('lambda', 'custom_resources', 'born_mark.py');
    const functions = inlineFunctions(core, SEED_PREFIX);
    expect(functions.map((fn) => [fn.Code.ZipFile, fn.Handler])).toStrictEqual([[source, 'index.handler']]);
    expect(source.length).toBeLessThanOrEqual(4096);
  });

  it('names the mark the review-date readers read', () => {
    const module = repoFile('lambda', 'shared', 'review_date_index.py');
    expect(module).toContain(`MARK_PARTITION: Final = '${MARK_PARTITION}'`);
    expect(module).toContain(`MARK_SORT: Final = '${MARK_SORT}'`);
    expect(module).toContain(`deployment.get('${ALL_SCOPES}') is True`);
  });

  it('may only describe its stack and voc-feedback, put the mark, use the key, and log', () => {
    expect(allowedSeedActions(seedStatements())).toStrictEqual(CREATION_SEED_ACTIONS);
    expect(allowing('cloudformation:DescribeStacks').map((statement) => statement.Resource))
      .toStrictEqual([{ Ref: 'AWS::StackId' }]);
    expect(allowing('dynamodb:DescribeTable').map((statement) => statement.Resource))
      .toStrictEqual([{ 'Fn::GetAtt': [feedbackTableId(core), 'Arn'] }]);
  });

  it('may PutItem in the mark partition of voc-aggregates only', () => {
    const puts = allowing('dynamodb:PutItem');
    expect(puts.map((statement) => statement.Resource))
      .toStrictEqual([{ 'Fn::GetAtt': [aggregatesTableId(core), 'Arn'] }]);
    expect(JSON.stringify(puts[0]?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [MARK_PARTITION] }));
  });

  it("uses the aggregates table's key only", () => {
    expectAggregatesKeyOnly(core, seedStatements());
  });

  it("carries the audit-row guard's non-writer Deny on voc-aggregates (it writes no audit row)", () => {
    const condition = JSON.stringify(expectNonWriterAuditDeny(core, seedStatements())?.Condition);
    expect([condition.includes('AUDIT#*'), condition.includes(MARK_PARTITION)]).toStrictEqual([true, false]);
  });
});
