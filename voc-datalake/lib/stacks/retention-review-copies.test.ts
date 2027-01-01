/**
 * (8.00.00, W7b item 6) The grants of the conversations' and memories' citation index (lib/stacks/retention-review-copies.ts,
 * lambda/shared/review_citations.py): voc-retention reads and rewrites other people's conversations and memories in a
 * policy of its own, reads and updates only, each held to its partitions and fields; the memory extractor puts its
 * index rows and reads the marks in `MEMCITE` alone; no role deletes in the index. The effective permissions, request
 * by request, are retention-policy-evaluation.test.ts's.
 */
import { readFileSync } from 'fs';
import { join } from 'path';

import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, roleStatements, statementActions } from '../test-support/iam-statements';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { CONVERSATION_FIELDS, CONVERSATION_KINDS, MEMCITE_PARTITIONS, SCOPE_KIND } from './retention-review-copies';

let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

function reviewCopiesPolicy() {
  const [found] = Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith('RetentionWorkerRetentionReviewCopiesPolicy'));
  // Its Allows (the audit-row guard adds its own Deny to a policy that updates a guarded table).
  return IamPolicySchema.parse(found?.[1]).Properties.PolicyDocument.Statement
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow');
}

describe('the citation index of the conversations and memories', () => {
  it('names the kinds and fields the Python reads (shared/conversations.py, shared/review_copies.py)', () => {
    expect(CONVERSATION_KINDS).toStrictEqual(['ASSISTANT_KIND', 'CHAT_KIND'].map((name) =>
      sourceStringConstant(name, 'lambda', 'shared', 'conversations.py')));
    const fields = CONVERSATION_FIELDS.map((field) => `'${field}'`).join(', ');
    expect(readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'review_copies.py'), 'utf-8'))
      .toContain(`CONVERSATION_FIELDS: Final = (${fields})`);
  });

  it('gives voc-retention reads and updates only, in a policy of its own', () => {
    const actions = reviewCopiesPolicy().map((statement) => statementActions(statement).join(','));
    actions.sort(byCodeUnit);
    // (8.00.00) G98's Query of a workspace's list of conversation owners, keys alone; G75's Query and update of a
    // persona job's result in voc-jobs; and (the PR #606 review) the erased person's own partitions' two Queries, moved
    // here from the listings policy, which reached IAM's managed-policy size; and (8.00.00 post-deploy) G98's Query of
    // each workspace owner's conversations for keys and `updated_at` (live: AccessDenied without it). (Q7: the person's
    // own memories' Query moved to the migration policy, this one needing the room; retention-role-permissions.test.ts.
    // Q6: and a saved document revision's update, its fourth UpdateItem, which this list had not caught up with.)
    expect(actions).toStrictEqual(['dynamodb:GetItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Query',
      'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Scan',
      'dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem']);
  });

  it('holds every one of them to its partitions, or (the chat records\' Scan) to the keys alone', () => {
    const conditions = reviewCopiesPolicy().map((statement) => JSON.stringify(statement.Condition));
    expect(conditions.every((condition) => condition.includes('dynamodb:LeadingKeys')
      || condition.includes('"dynamodb:Attributes":["pk","sk","kind","updated_at","scope_kind"]'))).toBe(true);
  });

  it('(8.00.00, decision #4) lets the walk stamp an assistant conversation\'s scope_kind (jobs/retention/scope_kinds.py)', () => {
    expect(SCOPE_KIND).toBe(sourceStringConstant('SCOPE_KIND', 'lambda', 'shared', 'conversations.py'));
    const updates = reviewCopiesPolicy().filter((statement) => statementActions(statement).includes('dynamodb:UpdateItem')
      && JSON.stringify(statement.Condition).includes('USER#*'));
    expect(updates).toHaveLength(1);
    expect(JSON.stringify(updates[0]?.Condition)).toContain(`"${SCOPE_KIND}"`);
  });

  it('lets the memory extractor put index rows and read the marks in MEMCITE alone, and delete nowhere there', () => {
    const extractor = roleStatements(template, Object.keys(template.findResources('AWS::IAM::Role'))
      .find((id) => id.startsWith('MemoryWorkersMemoryExtractorRole')) ?? '')
      .filter((statement) => statement.resource.includes('Aggregates'));
    expect(extractor.map((statement) => statement.actions.join(',')).sort(byCodeUnit)).toStrictEqual([
      'dynamodb:BatchGetItem', 'dynamodb:GetItem', 'dynamodb:PutItem']);
    expect(JSON.stringify(template.toJSON())).toContain(JSON.stringify({ 'ForAllValues:StringLike': {
      'dynamodb:LeadingKeys': [...MEMCITE_PARTITIONS] } }));
  });

  it('(review cdk-iam-07) never lets a GetItem of voc-retention\'s limited to named attributes read a whole row', () => {
    // A GetItem with no projection names no attribute, which `ForAllValues` passes vacuously: each limited read also
    // requires the key (`Null` false), as table-write-grants.ts `projectedGetItem`.
    const statements = Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith('RetentionWorkerRetention'))
      .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
      .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'
        && statementActions(statement).includes('dynamodb:GetItem')
        && JSON.stringify(statement.Condition ?? {}).includes('"ForAllValues:StringEquals":{"dynamodb:Attributes"'));
    expect(statements.length).toBeGreaterThan(0);
    expect(statements.filter((statement) => !JSON.stringify(statement.Condition)
      .includes('"Null":{"dynamodb:Attributes":"false"}')).map((statement) => statement.Sid ?? '(no sid)'))
      .toStrictEqual([]);
  });
});
