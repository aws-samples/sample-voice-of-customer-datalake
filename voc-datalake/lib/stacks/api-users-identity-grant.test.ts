/**
 * The users API's one Query (8.00.00, G64; lambda/shared/identity_rows.py `remembered`, shared/erasure_accounts.py):
 * the accounts an address named, read back for an erasure's accounts phase. On voc-aggregates' base table only (the
 * read names no index), and only on the `IDENTITY#` partitions: the role reads no other partition of it by Query.
 */
import { describe, expect, it } from 'vitest';

import { apiTemplate, policyStatementsOf } from '../test-support/api-stack-template';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { IDENTITY_PARTITIONS } from '../utils/identity-rows';

describe('the users API\'s Query of the remembered accounts', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('names the partitions identity_rows.py writes', () => {
    expect(IDENTITY_PARTITIONS).toStrictEqual(
      [`${sourceStringConstant('IDENTITY_PREFIX', 'lambda', 'shared', 'identity_rows.py')}*`]);
  });

  it('is one statement on voc-aggregates, the table itself, pinned to the IDENTITY# partitions', () => {
    // (its other Query, of the workspaces table's memberships, is pinned in api-stack-lambda-iam.test.ts)
    const queries = policyStatementsOf(apiTemplate(), 'UsersLambdaRole')
      .filter((statement) => statement.actions.includes('dynamodb:Query') && statement.resource.includes('Aggregates'));
    expect(queries.map((statement) => [statement.actions, statement.condition])).toStrictEqual([[
      ['dynamodb:Query'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['IDENTITY#*'] } },
    ]]);
    expect(queries.map((statement) => statement.resource.includes('/index/'))).toStrictEqual([false]);
  });
});
