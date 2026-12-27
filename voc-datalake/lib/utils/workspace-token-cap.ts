/**
 * The optional daily token cap per workspace (8.00.00, G34; docs/multi-workspace.md "A daily token cap per workspace",
 * docs/deployment.md): `-c workspaceDailyTokens=<n>`, off by default and no fixed cost either way (two DynamoDB
 * requests per model call made for a workspace, on demand).
 *
 * With it, on every Lambda whose role holds the Claude grant (claude-model-grant.ts `grantClaudeModels` marks it:
 * every Python and Node Bedrock caller of the app), this aspect sets
 * - `WORKSPACE_DAILY_TOKENS` (n) and `WORKSPACE_TOKENS_TABLE` (voc-aggregates), which lambda/shared/
 *   workspace_token_cap.py, lambda/stream/src/lib/workspace-token-cap.ts and the product-document extractor's mirror
 *   read, and
 * - attaches to its role the one customer-managed policy of the cap, made in the table's stack (VocCoreStack: no
 *   resource in VocApiStack, whose count is at its ceiling, api-engagement-budget.test.ts; a role of another stack
 *   attaches it by importing its ARN, as api-core-policies.ts's): GetItem and UpdateItem of voc-aggregates held by
 *   `dynamodb:LeadingKeys` to one workspace id's `WS#ws_<26 ?>#TOKENS` rows (never the deployment's, never an
 *   `AUDIT#` row) and by `dynamodb:Attributes` to their keys, `tokens` and `ttl`, no values returned; the table's key
 *   only through DynamoDB. One more managed policy on each such role (IAM's quota is 10 a role).
 * Without the flag nothing is set, granted or made: every template is unchanged. A role that is no Lambda's (an
 * AgentCore runtime's: the voice relay, the engineering agents) gets neither. The value is checked at synth
 * ({@link workspaceDailyTokens}).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';

export const WORKSPACE_DAILY_TOKENS_CONTEXT_KEY = 'workspaceDailyTokens';
/** LOCKSTEP with lambda/shared/workspace_token_cap.py `CAP_ENV` / `TABLE_ENV`. */
export const WORKSPACE_DAILY_TOKENS_ENV = 'WORKSPACE_DAILY_TOKENS';
export const WORKSPACE_TOKENS_TABLE_ENV = 'WORKSPACE_TOKENS_TABLE';
/** The flag's range: below 1,000 tokens a day no call would pass; above a trillion it caps nothing. */
export const MIN_DAILY_TOKENS = 1_000;
export const MAX_DAILY_TOKENS = 1_000_000_000_000;
/** The day rows' partitions (lambda/shared/ws_repo.py `token_day_pk`) and the attributes the grant allows. */
export const TOKEN_DAY_PARTITIONS = `WS#${WORKSPACE_ID_PATTERN}#TOKENS`;
export const TOKEN_DAY_ATTRIBUTES = ['pk', 'sk', 'tokens', 'ttl'] as const;
const POLICY_ID = 'WorkspaceTokenCapPolicy';

/**
 * The cap the scope's context sets, or undefined (off: absent, empty or `false`); a value that is not a whole number
 * from {@link MIN_DAILY_TOKENS} to {@link MAX_DAILY_TOKENS} fails the synth with what it takes.
 */
export function workspaceDailyTokens(scope: IConstruct): number | undefined {
  const raw: unknown = scope.node.tryGetContext(WORKSPACE_DAILY_TOKENS_CONTEXT_KEY);
  if (raw === undefined || raw === '' || raw === false || raw === 'false') return undefined;
  const value = wholeNumberOf(raw);
  if (!Number.isSafeInteger(value) || value < MIN_DAILY_TOKENS || value > MAX_DAILY_TOKENS) {
    throw new Error(`-c ${WORKSPACE_DAILY_TOKENS_CONTEXT_KEY} takes a whole number of tokens a workspace may use a UTC `
      + `day, from ${MIN_DAILY_TOKENS} to ${MAX_DAILY_TOKENS} (or false: no cap)`);
  }
  return value;
}

/** A context value as a number: a number as given (`-c` in cdk.json), digits as a string (`-c` on the command line);
 *  NaN for anything else. */
function wholeNumberOf(raw: unknown): number {
  if (typeof raw === 'number') return raw;
  if (typeof raw === 'string' && /^\d+$/.test(raw.trim())) return Number(raw.trim());
  return Number.NaN;
}

/** Roles granted the Claude models (claude-model-grant.ts): the Lambdas the cap reaches. */
const modelRoles = new WeakSet<iam.IRole>();

export function markModelRole(role: iam.IRole): void {
  modelRoles.add(role);
}

/** The cap's one policy, in the table's stack, made on first use. */
function capPolicy(table: dynamodb.ITable): iam.ManagedPolicy {
  const stack = cdk.Stack.of(table);
  const existing = stack.node.tryFindChild(POLICY_ID);
  if (existing instanceof iam.ManagedPolicy) return existing;
  const statements = [new iam.PolicyStatement({
    sid: 'WorkspaceDailyTokens', actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'], resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [TOKEN_DAY_PARTITIONS] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...TOKEN_DAY_ATTRIBUTES] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  })];
  if (table.encryptionKey !== undefined) {
    statements.push(new iam.PolicyStatement({
      sid: 'WorkspaceDailyTokensKey', actions: ['kms:Decrypt', 'kms:GenerateDataKey'],
      resources: [table.encryptionKey.keyArn],
      conditions: { StringEquals: { 'kms:ViaService': `dynamodb.${stack.region}.amazonaws.com` } },
    }));
  }
  return new iam.ManagedPolicy(stack, POLICY_ID, {
    description: 'The optional daily token cap per workspace: its WS#<id>#TOKENS rows of voc-aggregates only',
    statements,
  });
}

/** Sets the cap's env on every Lambda whose role holds the Claude grant, and gives that role the cap's policy. */
class WorkspaceTokenCapAspect implements cdk.IAspect {
  constructor(private readonly dailyTokens: number, private readonly table: dynamodb.ITable) {}

  public visit(node: IConstruct): void {
    if (!(node instanceof lambda.Function) || node.role === undefined || !modelRoles.has(node.role)) return;
    node.addEnvironment(WORKSPACE_DAILY_TOKENS_ENV, String(this.dailyTokens));
    node.addEnvironment(WORKSPACE_TOKENS_TABLE_ENV, this.table.tableName);
    node.role.addManagedPolicy(capPolicy(this.table));
  }
}

/** The cap on the Lambdas under `scope` (app-aspects.ts); a no-op without the flag. `aggregatesTable`: voc-aggregates,
 *  which must be given when the flag is set. */
export function applyWorkspaceTokenCap(scope: IConstruct, aggregatesTable: dynamodb.ITable | undefined): void {
  const dailyTokens = workspaceDailyTokens(scope);
  if (dailyTokens === undefined) return;
  if (aggregatesTable === undefined) {
    throw new Error(`-c ${WORKSPACE_DAILY_TOKENS_CONTEXT_KEY}: the app's aspects need voc-aggregates (auditRowTables)`);
  }
  cdk.Aspects.of(scope).add(new WorkspaceTokenCapAspect(dailyTokens, aggregatesTable));
}
