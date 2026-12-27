/**
 * The engineering runtime's learning loop (a run's retrospective, lambda/engineering/learning/): the supervisor role's
 * grants for it, with -c engineeringAgents=true. Split out of engineering-runtime.test.ts (its size), on the same
 * fixture (test-support/engineering-runtime-fixture.ts).
 */
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import {
  count, engineeringOnStack, policyText, runtimeStack, supervisorEnv,
} from '../test-support/engineering-runtime-fixture';
import {
  REPO_PARTITIONS, StatementsSchema, supervisorStatementsOf,
} from '../test-support/engineering-supervisor-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { ENGINEERING_WORKSPACE_READER_SERVICES } from './dlq-alarms';
import { benchmarkCaseIds } from './engineering-benchmark-cases';
import { PACK_DRAFT_ATTRIBUTES, PACK_DRAFT_UPDATES, TENETS_DRAFT_ATTRIBUTES } from './engineering-runtime-grants';

describe('the learning loop (a run\'s retrospective, lambda/engineering/learning/), with -c engineeringAgents=true',
  { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();
  /** The supervisor role's statements, parsed (test-support/engineering-supervisor-statements.ts). */
  const supervisorStatements = () => supervisorStatementsOf(on.template);

  /** voc-agents in the stack fixture (its logical id). */
  const AGENTS_TABLE = /"Agents[0-9A-F]{8}"/;

  /** The supervisor role's statement with `sid`. */
  function statement(sid: string): Record<string, unknown> | undefined {
    return supervisorStatements().find((found) => found.Sid === sid);
  }

  it.each([
    ['LearningCoachSkills', 'dynamodb:GetItem', 'WS#*#SKILL#*'],
    ['LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query'], 'WS#*#AMEM#ROLE#*'],
  ])('grants the runtime %s on those partitions only, reads only (G155: the writes are the writer\'s)', (sid, actions, partition) => {
    expect(statement(sid)).toMatchObject({
      Effect: 'Allow', Action: actions,
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] } },
    });
  });

  it('never lets the runtime write a person\'s memories, touch a knowledge pack or delete a learning row', () => {
    // (W7d: but the writers' fence's read of a workspace's META status in voc-workspaces, `WS#*` held to its status;
    // 8.00.00: and a flow's memory steps' read, engineering-learning-grants.test.ts; their repo write is the
    // proposal writer's, engineering-proposals.test.ts)
    const memorySteps = ['FlowMemoryReads'];
    const supervisor = JSON.stringify(supervisorStatements().filter((s) => !JSON.stringify(s.Condition ?? {}).includes('"status"]') && !memorySteps.includes(String(s.Sid))));
    expect(supervisor).not.toMatch(/AMEM#PERSON|AMEM#REPO|AMEM#\*|#KNOW|WS#\*"/);
    expect(memorySteps.map((sid) => statement(sid)?.Effect)).toStrictEqual(['Allow']);
    expect(statement('FlowRepositoryMemoryWrites')).toBeUndefined();
    // (the registry's, above; the voc-agents Deny of the hard cap's rows names it too, as a Deny)
    expect(JSON.stringify(supervisorStatements().filter((found) => found.Effect !== 'Deny'))
      .match(/dynamodb:DeleteItem/g)).toHaveLength(1);
  });

  it('reads only the gate records in the workspace bucket, never listing or writing them', () => {
    const gate = statement('LearningReadsGateRecords');
    expect(gate).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
    expect(JSON.stringify(gate?.Resource))
      .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_gate\/attempt-\*\/record\.json"/);
  });

  it('reads only the plan reviewers\' reviews for a plan check, never another review or a listing (7.608.00)', () => {
    const reviews = statement('ReadPlanReviews');
    expect(reviews).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
    expect(JSON.stringify(reviews?.Resource))
      .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/plan-reviewer-\*\/commits\/\*\/_review\/attempt-\*\/review\.json"/);
  });

  it('never retries an asynchronous invocation of the runtime (each learning step is claimed once)', () => {
    const [fn] = Object.keys(on.template.findResources('AWS::Lambda::Function', {
      Properties: { FunctionName: 'voc-engineering-runtime' },
    }));
    expect(count(on.template, 'AWS::Lambda::EventInvokeConfig', {
      FunctionName: { Ref: fn }, MaximumRetryAttempts: 0,
    })).toBe(1);
  });

  it('hands the retrospective on to the runtime function itself, by name', () => {
    const invoke = statement('LearningHandsOnToItself');
    expect(invoke).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
    expect(JSON.stringify(invoke?.Resource)).toMatch(/:function:voc-engineering-runtime"\]\]\}$/);
  });

  it('asks the report builder by name for a run\'s reports (8.00.00)', () => {
    // (8.00.00) the report builder, by name: a run's reports at its end and after each lesson (reports/requests.py)
    const reports = statement('AskTheReportBuilder');
    expect(reports).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
    expect(JSON.stringify(reports?.Resource)).toMatch(/:function:voc-engineering-reports"\]\]\}$/);
    expect(supervisorEnv(on.template).ENGINEERING_REPORTS_FUNCTION).toBe('voc-engineering-reports');
  });

  it('asks the memory API by name for a flow\'s company recall (8.00.00)', () => {
    // (8.00.00) the memory API, by name: a flow's memory step's company recall (runtime/company_memory.py)
    const memory = statement('FlowMemoryRecall');
    expect(memory).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
    expect(JSON.stringify(memory?.Resource)).toMatch(/:function:voc-memory-api"\]\]\}$/);
    expect(supervisorEnv(on.template).MEMORY_FUNCTION).toBe('voc-memory-api');
  });

  it('invokes nothing but itself, the cache writer, the report builder, the memory API and the learning loop\'s writer',
    () => {
      // (the others: the checkout cache's writer, engineering-cache.test.ts; the broker, only through its function URL,
      // for the reactions read, engineering-reactions.test.ts; the learning loop's writer, engineering-proposals.test.ts)
      expect(policyText(on.template, 'EngineeringSupervisorRole').match(/lambda:InvokeFunction"/g)).toHaveLength(6);
    });

  it('lets the runtime call the allowlisted Claude models (the coach), and the delivery none', () => {
    const attachedTo = (role: string): number => count(on.template, 'AWS::IAM::ManagedPolicy', {
      Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(role) }]),
      PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
        Sid: 'ClaudeProfiles', Action: 'bedrock:InvokeModel',
      })]) }),
    });
    expect(attachedTo('EngineeringSupervisorRole')).toBeGreaterThan(0);
    expect(attachedTo('EngineeringDeliveryRole')).toBe(0);
  });

  const agentModelPolicies = (template: Template) => Object.values(template.findResources('AWS::IAM::ManagedPolicy', {
    Properties: { PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
      Sid: 'AgentClaudeProfiles', Action: ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
    })]) }) },
  }));
  const FABLE_PRICE = JSON.stringify({ 'global.anthropic.claude-fable-5-2': { input: '8', output: '40' } });

  it('grants the agents\' own model (Fable 5.2) by default, priced by the runtime\'s defaults (7.614.00)', () => {
    // (7.607.00 to 7.613.00: to nobody until -c engineeringModelPrices priced it; the harness still waits on the
    // account's data retention, engineering-fable-retention.test.ts)
    const [policy, ...more] = agentModelPolicies(on.template);
    expect(more).toStrictEqual([]);
    expect(JSON.stringify(policy)).toContain('inference-profile/global.anthropic.claude-fable-5-2');
    expect(JSON.stringify(policy?.Properties.Roles)).not.toMatch(/EngineeringSupervisorRole|EngineeringDeliveryRole/);
  });

  it('grants a priced Fable 5.2 in one policy of its own, to the agent roles alone, and in no other (7.607.00)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE });
    const [policy, ...more] = agentModelPolicies(template);
    expect(more).toStrictEqual([]);
    const text = JSON.stringify(policy);
    expect(text).toContain('inference-profile/global.anthropic.claude-fable-5-2');
    // (never the shared allowlist's: every IAM policy naming Fable is this one; its price is in the Lambdas' setting)
    const iam = ['AWS::IAM::ManagedPolicy', 'AWS::IAM::Policy'].flatMap((type) => Object.values(template.findResources(type)));
    expect(iam.filter((resource) => JSON.stringify(resource).includes('claude-fable'))).toStrictEqual([policy]);
    expect(JSON.stringify(policy?.Properties.Roles)).not.toMatch(/EngineeringSupervisorRole|EngineeringDeliveryRole/);
  }, SYNTH_TIMEOUT_MS);

  it('attaches a priced Fable 5.2\'s policy to the agent roles (7.607.00)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE });
    expect(JSON.stringify(agentModelPolicies(template)[0]?.Properties.Roles)).toMatch(/Fixer/);
  }, SYNTH_TIMEOUT_MS);

  it('never attaches it to a role on Kiro, which never calls Bedrock\'s Fable (Kiro\'s is Kiro\'s, 7.616.00)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE,
      engineeringHarness: 'kiro:fixer' });
    const roles = JSON.stringify(agentModelPolicies(template)[0]?.Properties.Roles);
    expect(roles).not.toMatch(/Fixer/);
    expect(roles).toMatch(/Builder/);
  }, SYNTH_TIMEOUT_MS);

  it('runs under a service the denied-reads alarm sums (it reads the gate records as missing when denied)', () => {
    expect(supervisorEnv(on.template).POWERTOOLS_SERVICE_NAME).toBe(ENGINEERING_WORKSPACE_READER_SERVICES[3]);
  });

  it('writes an issue\'s trusted triage row create-only: PutItem on ISSUE_TRIAGE#* alone (7.50.00)', () => {
    expect(statement('IssueTriageRows')).toMatchObject({
      Effect: 'Allow', Action: 'dynamodb:PutItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['ISSUE_TRIAGE#*'] } },
    });
    expect(JSON.stringify(statement('IssueTriageRows')?.Resource)).toMatch(AGENTS_TABLE);
    expect(statement('DenyHardCapWrites')).toMatchObject({ Effect: 'Deny' });
  });

  it('lets the runtime update or delete no triage row and write no other part of voc-agents', () => {
    const supervisor = policyText(on.template, 'EngineeringSupervisorRole');
    expect(supervisor).not.toMatch(/"dynamodb:(UpdateItem|DeleteItem|BatchWriteItem)"[^}]*ISSUE_TRIAGE/);
    const agentsWrites = supervisorStatements().filter((found) => AGENTS_TABLE.test(JSON.stringify(found.Resource))
      && found.Effect !== 'Deny' && /PutItem|UpdateItem|DeleteItem/.test(JSON.stringify(found)));
    expect(agentsWrites.map((found) => found.Sid)).toStrictEqual(['IssueTriageRows', 'KiroListingRows']);
  });

  it('reads only the understanders\' recorded triage objects at a run\'s end, never listing or writing them', () => {
    const records = statement('IssueTriageRecords');
    expect(records).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
    expect(JSON.stringify(records?.Resource))
      .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_triage\/\*"/);
    expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/_triage|ISSUE_TRIAGE/);
  });

  /** Every statement of the supervisor's role: its inline policies' and the managed ones CDK moves a long one's into. */
  function everyStatement(): Record<string, unknown>[] {
    const roles = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }]) } };
    return [...Object.values(on.template.findResources('AWS::IAM::Policy', roles)),
      ...Object.values(on.template.findResources('AWS::IAM::ManagedPolicy', roles))]
      .flatMap((policy) => StatementsSchema.parse(policy.Properties?.PolicyDocument?.Statement));
  }

  it('drafts the tenets at a Tenets run\'s end with a draft\'s attributes alone, never an acceptance (7.52.00)', () => {
    expect(everyStatement().find((found) => found.Sid === 'TenetsDrafts')).toMatchObject({
      Effect: 'Allow', Action: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
      Condition: {
        // (7.58.00: the workspace's own; never the agent memory's WS#<ws>#AMEM#REPO#…, core-buckets.test.ts)
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': TENETS_DRAFT_ATTRIBUTES },
      },
    });
    const decided = ['accepted_version', 'accepted_digest', 'accepted_ids', 'decided_by', 'rendering_digest',
      'approved_version', 'approved_by'];
    expect(TENETS_DRAFT_ATTRIBUTES.filter((attribute) => decided.includes(attribute))).toStrictEqual([]);
    const repositoryWriters = everyStatement().filter((found) => JSON.stringify(found.Condition ?? {})
      .includes('REPO') && /PutItem|UpdateItem|DeleteItem/.test(JSON.stringify(found.Action)));
    // (7.114.00: and an Understand run's pack drafts, below)
    expect(repositoryWriters.map((found) => found.Sid).sort((a, b) => String(a).localeCompare(String(b), 'en')))
      .toStrictEqual(['PackDraftRows', 'PackDraftUpdates', 'TenetsDrafts']);
  });

  it('puts an Understand run\'s pack drafts\' rows with a draft\'s attributes alone, never an approval (7.114.00)', () => {
    expect(everyStatement().find((found) => found.Sid === 'PackDraftRows')).toMatchObject({
      Effect: 'Allow', Action: 'dynamodb:PutItem',
      Condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': PACK_DRAFT_ATTRIBUTES },
      },
    });
    const decided = ['approved_version', 'approved_by', 'approved_at', 'rendering_digest', 'accepted_version'];
    expect(PACK_DRAFT_ATTRIBUTES.filter((attribute) => decided.includes(attribute))).toStrictEqual([]);
    expect(PACK_DRAFT_ATTRIBUTES).toStrictEqual(expect.arrayContaining(['versions', 'built_from', 'run_id']));
  });

  it('updates only the counter\'s versions and the run\'s drafted and failed for them (7.114.00)', () => {
    const updates = ['pk', 'sk', 'versions', 'drafted', 'failed'];
    expect(everyStatement().find((found) => found.Sid === 'PackDraftUpdates')).toMatchObject({
      Effect: 'Allow', Action: 'dynamodb:UpdateItem',
      Condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': updates },
      },
    });
    expect(PACK_DRAFT_UPDATES).toStrictEqual(updates);
  });

  describe('an Understand run\'s pack drafts\' objects (7.114.00)', () => {
    const bySid = (sid: string) => everyStatement().find((found) => found.Sid === sid);
    const versions = /"Workspace\w*","Arn"\]\},"\/ws\/default\/knowledge\/\*\/\*\/v\*\/\*"/;

    it('reads the mappers\' notes only, never listing or writing them', () => {
      expect(bySid('PackNotes')).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
      expect(JSON.stringify(bySid('PackNotes')?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/default\/runs\/\*\/\*\/commits\/\*\/\*\/attempt-\*\/\*\.jsonl"/);
      // (8.00.00) and the mappers' listings beside them, the kept citations' check
      expect(JSON.stringify(bySid('PackNotes')?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/default\/runs\/\*\/\*\/commits\/\*\/\*\/attempt-\*\/listing\.json"/);
    });

    it('reads the packs\' versions and writes a version\'s objects alone, never a delete or a run\'s key', () => {
      // (the approved one a draft starts from; create-only puts: the bucket refuses one without If-None-Match)
      expect(bySid('PackVersionObjects')).toMatchObject({ Effect: 'Allow', Action: ['s3:GetObject', 's3:PutObject'] });
      expect(JSON.stringify(bySid('PackVersionObjects')?.Resource)).toMatch(versions);
      expect(JSON.stringify(bySid('PackVersionObjects'))).not.toMatch(/DeleteObject|\/runs\//);
    });

    it('gives the delivery role none of them', () => {
      expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/\/knowledge\/|attempt-\*\/\*\.jsonl/);
    });
  });

  it('reads the tenets\' counter and the understanders\' tenets records alone for it, the delivery neither (7.52.00)', () => {
    // (the counter: the triage's hard lock and the draft's number)
    expect(everyStatement().find((found) => found.Sid === 'TenetsReads')).toMatchObject({
      Effect: 'Allow', Action: 'dynamodb:GetItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS } },
    });
    const records = everyStatement().find((found) => found.Sid === 'TenetsRecords');
    expect(records).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
    expect(JSON.stringify(records?.Resource))
      .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_tenets\/\*"/);
    expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/_tenets|REPO#/);
  });

  it('names the benchmark\'s shipped cases for the coach', () => {
    expect(benchmarkCaseIds()).toStrictEqual(
      ['divide-floor-bug', 'duration-hours-feature', 'monorepo-units-bug', 'pagination-review', 'slug-cut-bug']);
    expect(supervisorEnv(on.template).ENGINEERING_BENCHMARK_CASES).toBe(JSON.stringify(benchmarkCaseIds()));
  });
});
