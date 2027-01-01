/**
 * voc-engineering-proposals, the learning loop's writer (8.00.00, G155; engineering-proposals.ts): with the module, one
 * pay-per-use function whose role writes the skills', lessons', scorecards' and (8.00.00) repositories' memories'
 * partitions (a skill's update the counter alone), deletes nothing, reads a workspace's status (the writers' fence)
 * and is invoked by the runtime alone; the runtime's role reads those partitions and writes none of them.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { count, engineeringOnStack, functionEnv, runtimeStack } from '../test-support/engineering-runtime-fixture';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { policiesAttachedTo } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { REPO_PARTITIONS } from '../test-support/engineering-supervisor-statements';
import { engineeringScoped } from '../test-support/iam-conditions';
import {
  KNOWLEDGE_DRAFT_PUTS, KNOWLEDGE_DRAFT_UPDATES, PROPOSALS_FUNCTION, PROPOSALS_FUNCTION_ENV, PROPOSALS_TIMEOUT_SECONDS,
  REPOSITORY_MEMORY_TAIL, ROLE_MEMORY_TAIL, RUN_TAIL, SCORECARD_TAIL, SKILL_BENCHMARK_ATTRIBUTES, SKILL_HISTORY_TAIL,
  SKILL_TAIL,
} from './engineering-proposals';

/** (8.00.00) Each family's partitions: `default`'s and one workspace id's, never `WS#*#<tail>`. */
const SKILL_PARTITIONS = engineeringScoped(SKILL_TAIL);
const ROLE_MEMORY_PARTITIONS = engineeringScoped(ROLE_MEMORY_TAIL);
const SCORECARD_PARTITIONS = engineeringScoped(SCORECARD_TAIL);
const REPOSITORY_MEMORY_PARTITIONS = engineeringScoped(REPOSITORY_MEMORY_TAIL);
const RUN_PARTITIONS = engineeringScoped(RUN_TAIL);
/** (Stream A4) A skill's history rows: the platform's benchmark record's `benchmarked` row. */
const SKILL_HISTORY_PARTITIONS = engineeringScoped(SKILL_HISTORY_TAIL);

const StatementSchema = z.looseObject({
  Sid: z.string().optional(), Effect: z.string().optional(), Action: z.unknown(), Resource: z.unknown().optional(),
  Condition: z.record(z.string(), z.record(z.string(), z.unknown())).optional(),
});
const PolicySchema = z.looseObject({ Properties: z.looseObject({
  Roles: z.array(z.unknown()).optional(),
  PolicyDocument: z.looseObject({ Statement: z.array(StatementSchema) }),
}) });
type Statement = z.infer<typeof StatementSchema>;

/** Every statement of the policies (inline and managed) attached to the role whose logical id contains `roleId`. */
function statementsOf(template: Template, roleId: string): Statement[] {
  return policiesAttachedTo(template, roleId).flatMap((policy) => PolicySchema.parse(policy).Properties.PolicyDocument.Statement);
}

const actionsOf = (statement: Statement): string[] => [statement.Action].flat().map(String);
const partitionsOf = (statement: Statement): string[] =>
  [statement.Condition?.['ForAllValues:StringLike']?.['dynamodb:LeadingKeys'] ?? []].flat().map(String);
const LEARNING = [...SKILL_PARTITIONS, ...ROLE_MEMORY_PARTITIONS, ...SCORECARD_PARTITIONS,
  ...REPOSITORY_MEMORY_PARTITIONS];
/** (8.00.00, the PR #606 review, cdk-04) and a run's knowledge drafts, in the repositories' partitions. */
const WRITTEN = [...LEARNING, ...REPO_PARTITIONS, ...SKILL_HISTORY_PARTITIONS];
const WRITES = ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'];

describe('the learning loop\'s writer', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('is not built with the module off', () => {
    const { template } = runtimeStack(ENGINEERING_OFF);
    expect(count(template, 'AWS::Lambda::Function', { FunctionName: PROPOSALS_FUNCTION })).toBe(0);
  });

  describe('with -c engineeringAgents=true', () => {
    const on = engineeringOnStack();
    const writer = (): Statement[] => statementsOf(on.template, 'EngineeringProposalsRole');

    it('is one pay-per-use function on the engineering tree, waited for and never retried', () => {
      expect(count(on.template, 'AWS::Lambda::Function', {
        FunctionName: PROPOSALS_FUNCTION, Handler: 'engineering/proposals/handler.lambda_handler',
        Timeout: PROPOSALS_TIMEOUT_SECONDS, MemorySize: 256,
      })).toBe(1);
      expect(Object.keys(functionEnv(on.template, PROPOSALS_FUNCTION)).sort(byCodeUnit)).toStrictEqual(
        ['ENGINEERING_TABLE', 'LOG_LEVEL', 'POWERTOOLS_SERVICE_NAME', 'WORKSPACES_TABLE']);
      const [fn] = Object.keys(on.template.findResources('AWS::Lambda::Function', {
        Properties: { FunctionName: PROPOSALS_FUNCTION } }));
      expect(count(on.template, 'AWS::Lambda::EventInvokeConfig', {
        FunctionName: { Ref: fn }, MaximumRetryAttempts: 0 })).toBe(1);
    });

    it.each([
      ['ProposalSkillRows', ['dynamodb:GetItem', 'dynamodb:PutItem'], SKILL_PARTITIONS],
      ['ProposalSkillCounter', 'dynamodb:UpdateItem', SKILL_PARTITIONS],
      ['ProposalRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
        ROLE_MEMORY_PARTITIONS],
      ['ProposalScorecards', 'dynamodb:PutItem', SCORECARD_PARTITIONS],
      // (stream A4, op `benchmark`: the history row of the platform's benchmark record, put only if new)
      ['ProposalSkillHistory', 'dynamodb:PutItem', SKILL_HISTORY_PARTITIONS],
      // (8.00.00, the writer's op `repo_memory`: a flow's memory write of scope `repo`, E2c's)
      ['ProposalRepositoryMemory', ['dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
        REPOSITORY_MEMORY_PARTITIONS],
    ])('grants the writer %s on those partitions only', (sid, actions, partition) => {
      expect(writer().find((statement) => statement.Sid === sid)).toMatchObject({
        Effect: 'Allow', Action: actions,
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partition } },
      });
    });

    it('updates a skill\'s partition only in its counter and (stream A4) a version\'s benchmark record: never '
      + 'HEAD.current_version, never any other attribute', () => {
      expect(writer().find((statement) => statement.Sid === 'ProposalSkillCounter')?.Condition).toStrictEqual({
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': SKILL_PARTITIONS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'versions'] },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
      });
      expect(writer().find((statement) => statement.Sid === 'ProposalSkillBenchmark')).toMatchObject({
        Action: 'dynamodb:UpdateItem',
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': SKILL_PARTITIONS },
          'ForAllValues:StringEquals': {
            'dynamodb:Attributes': ['pk', 'sk', 'benchmark_run', 'benchmark_gate', 'status', 'expected_case'] },
          StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
        },
      });
      const skillUpdates = writer().filter((statement) => actionsOf(statement).includes('dynamodb:UpdateItem')
        && partitionsOf(statement).some((key) => SKILL_PARTITIONS.includes(key)));
      expect(skillUpdates.map((statement) => statement.Sid)).toStrictEqual(['ProposalSkillCounter', 'ProposalSkillBenchmark']);
      expect(SKILL_BENCHMARK_ATTRIBUTES).not.toContain('current_version');
    });

    it('reads a run\'s META only in its run_id and connection, the repo_memory write\'s ownership check', () => {
      const reads = writer().filter((statement) => partitionsOf(statement).some((key) => RUN_PARTITIONS.includes(key)));
      expect(reads).toStrictEqual([{
        Sid: 'ProposalRunConnection', Effect: 'Allow', Action: 'dynamodb:GetItem',
        Resource: expect.anything(),
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RUN_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'run_id', 'connection'] },
          StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
          // (review cdk-iam-05) a GetItem with no projection names no attribute: never the whole META.
          Null: { 'dynamodb:Attributes': 'false' },
        },
      }]);
    });

    it('deletes nothing, and writes no partition but the learning loop\'s and the knowledge drafts\'', () => {
      const writes = writer().filter((statement) => actionsOf(statement).some((action) => WRITES.includes(action)));
      expect(writes.flatMap(actionsOf)).not.toContain('dynamodb:DeleteItem');
      expect(writes.flatMap(actionsOf)).not.toContain('dynamodb:BatchWriteItem');
      for (const statement of writes) expect(WRITTEN).toStrictEqual(expect.arrayContaining(partitionsOf(statement)));
      expect(writes.every((statement) => partitionsOf(statement).length > 0)).toBe(true);
    });

    it('(review cdk-04) writes a run\'s knowledge drafts with their attributes alone: counters moved, never an acceptance', () => {
      const bySid = (sid: string) => writer().find((statement) => statement.Sid === sid);
      expect([bySid('ProposalKnowledgeReads'), bySid('ProposalKnowledgeDrafts'), bySid('ProposalKnowledgeCounters')]
        .map((statement) => [statement?.Action, statement?.Condition])).toStrictEqual([
        ['dynamodb:GetItem', { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS } }],
        ['dynamodb:PutItem', { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': KNOWLEDGE_DRAFT_PUTS } }],
        ['dynamodb:UpdateItem', { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'versions', 'drafted', 'failed'] },
          StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] } }],
      ]);
      const decided = ['accepted_version', 'accepted_digest', 'accepted_ids', 'decided_by', 'rendering_digest',
        'approved_version', 'approved_by', 'approved_at'];
      expect([...KNOWLEDGE_DRAFT_PUTS, ...KNOWLEDGE_DRAFT_UPDATES].filter((name) => decided.includes(name)))
        .toStrictEqual([]);
    });

    it('uses the stack\'s key through DynamoDB, for voc-engineering only, and reads a workspace\'s status', () => {
      expect(writer().find((statement) => statement.Sid === 'ProposalRowsKey')).toMatchObject({
        Action: ['kms:Decrypt', 'kms:GenerateDataKey'],
        Condition: { StringEquals: {
          'kms:ViaService': 'dynamodb.us-east-1.amazonaws.com',
          'kms:EncryptionContext:aws:dynamodb:tableName': { Ref: expect.stringMatching(/^Engineering/) },
        } },
      });
      expect(JSON.stringify(writer())).toContain('["pk","sk","status"]');
    });

    it('is invoked by the runtime\'s role alone, which names it, and neither the start nor the delivery', () => {
      const [fn] = Object.keys(on.template.findResources('AWS::Lambda::Function', {
        Properties: { FunctionName: PROPOSALS_FUNCTION } }));
      const arn = { 'Fn::GetAtt': [fn, 'Arn'] };
      expect(statementsOf(on.template, 'EngineeringSupervisorRole').find(
        (statement) => statement.Sid === 'LearningWritesThroughTheWriter')).toMatchObject({
        Effect: 'Allow', Action: 'lambda:InvokeFunction', Resource: arn });
      const invokers = [...Object.values(on.template.findResources('AWS::IAM::Policy')),
        ...Object.values(on.template.findResources('AWS::IAM::ManagedPolicy'))]
        .map((policy) => PolicySchema.parse(policy).Properties)
        .filter((policy) => JSON.stringify(policy.PolicyDocument.Statement).includes(JSON.stringify(arn)));
      expect(invokers.map((policy) => JSON.stringify(policy.Roles))).toStrictEqual(
        [expect.stringMatching(/EngineeringSupervisorRole/)]);
      expect(functionEnv(on.template, 'voc-engineering-runtime')[PROPOSALS_FUNCTION_ENV]).toStrictEqual({ Ref: fn });
      for (const name of ['voc-engineering-start', 'voc-engineering-delivery']) {
        expect(functionEnv(on.template, name)).not.toHaveProperty(PROPOSALS_FUNCTION_ENV);
      }
    });

    it('leaves the runtime\'s role no write on the skills\', lessons\', scorecards\' or repositories\' memories\' '
      + 'partitions (G155)', () => {
      const runtime = statementsOf(on.template, 'EngineeringSupervisorRole')
        .filter((statement) => statement.Effect !== 'Deny');
      const learning = runtime.filter((statement) => partitionsOf(statement).some((key) => LEARNING.includes(key)));
      expect(learning.map((statement) => [statement.Sid, statement.Action])).toStrictEqual([
        ['LearningCoachSkills', 'dynamodb:GetItem'],
        ['LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query']],
        // (8.00.00: a flow's memory read, the repositories' and the run starter's memories, read only)
        ['FlowMemoryReads', 'dynamodb:Query'],
      ]);
      // (nor through a wider pattern: no runtime Allow names a WS#*#SKILL, AMEM or SCORE partition otherwise)
      const writes = runtime.filter((statement) => actionsOf(statement).some((action) => WRITES.includes(action)));
      expect(JSON.stringify(writes)).not.toMatch(/#SKILL#|#AMEM#|#SCORE#/);
    });
  });
});
