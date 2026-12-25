/**
 * Only a Kiro session can read the Kiro key (7.615.00; voc-lead's 19:41 and 21:53, the models note's test 2). The
 * launcher (lambda/engineering/runtime/launcher.py) assumes a native session with `NATIVE_SESSION_POLICY` and a Kiro
 * session with none; its JSON copy (`native_session_policy.json`, held equal to it by
 * test_engineering_supervisor.py) is evaluated here against the role's own statements as synthesized: a session's
 * permissions are what its role allows and its session policy allows, an explicit Deny in either winning.
 *
 * The evaluator, for what these requests reach (one SSM read, and each action the role is granted): actions and
 * resources as globs, a resource CloudFormation builds (`Fn::Join`) rendered with the test stack's own partition,
 * region and account (any other token as `TOKEN`). A statement with a condition that reaches the request, NotAction or
 * NotResource is refused, not guessed (as retention-policy-evaluation.test.ts refuses what it does not model), but for
 * the session's `ws` tag (8.00.00, W5b): a request carries it, a `StringEquals` on `aws:PrincipalTag/ws` and the policy
 * variable in a resource are evaluated with it.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import type { Template } from 'aws-cdk-lib/assertions';
import { Match } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { CfnJoinSchema, CfnRefSchema } from '../test-support/cfn-render';
import { RawIamStatementSchema, evaluatedActions, globMatches } from '../test-support/iam-statements';
import { runtimeStack } from '../test-support/engineering-runtime-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

type Statement = z.infer<typeof RawIamStatementSchema>;

const PolicyDocumentSchema = z.object({ Statement: z.array(RawIamStatementSchema) });
const PolicyResourceSchema = z.object({ Properties: z.object({ PolicyDocument: PolicyDocumentSchema }) });

/** The launcher's native session policy, as its JSON copy holds it. */
const NATIVE_SESSION_POLICY = PolicyDocumentSchema.parse(JSON.parse(readFileSync(
  join(__dirname, '../../lambda/engineering/runtime/native_session_policy.json'), 'utf8')));

/** One request: an action on one resource's ARN, by a session whose `ws` tag is `ws` (the run's scope, launcher.py;
 *  `default` by default: the deployment's own). */
interface Request { readonly action: string; readonly arn: string; readonly ws?: string }

const READ_KEY: Request = {
  action: 'ssm:GetParameter', arn: 'arn:aws:ssm:us-east-1:111111111111:parameter/voc/engineering-kiro/api-key',
};
const WS_A = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1';
const WS_B = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1B2';
/** (8.00.00, W5b) A workspace's own key (lambda/shared/engineering_parameters.py `scoped_name`). */
const readWorkspaceKey = (ws: string, session: string): Request => ({
  action: 'ssm:GetParameter', ws: session,
  arn: `arn:aws:ssm:us-east-1:111111111111:parameter/voc/engineering-kiro/ws/${ws}/api-key`,
});
/** The session tag a statement may name, as a policy variable in a resource or a key in a condition. */
const WS_TAG = 'aws:PrincipalTag/ws';

/** The test stack's own pseudo parameters (engineering-runtime-fixture.ts `runtimeStack`). */
const PSEUDO: Readonly<Record<string, string>> = {
  'AWS::Partition': 'aws', 'AWS::Region': 'us-east-1', 'AWS::AccountId': '111111111111', 'AWS::URLSuffix': 'amazonaws.com',
};

/** A resource element as an ARN: a string as it is, a `Fn::Join` joined with the pseudo parameters rendered. */
function render(element: unknown): string {
  if (typeof element === 'string') return element;
  const joined = CfnJoinSchema.safeParse(element);
  if (!joined.success) return 'TOKEN';
  const [separator, parts] = joined.data['Fn::Join'];
  return parts.map((part) => {
    if (typeof part === 'string') return part;
    const ref = CfnRefSchema.safeParse(part);
    return ref.success ? (PSEUDO[ref.data.Ref] ?? 'TOKEN') : 'TOKEN';
  }).join(separator);
}

/** Every statement of the role whose logical id contains `roleId`: its inline policies and managed ones attached. */
function roleStatements(template: Template, roleId: string): Statement[] {
  const attached = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(roleId) }]) } };
  const managed = Object.values(template.findResources('AWS::IAM::ManagedPolicy', attached));
  return [...Object.values(template.findResources('AWS::IAM::Policy', attached)), ...managed]
    .flatMap((policy) => PolicyResourceSchema.parse(policy).Properties.PolicyDocument.Statement);
}


/** Whether `statement` reaches `request`; a condition on one that does is refused (the module docstring), but the
 *  session's `ws` tag, which the request carries (a `StringEquals` on it, and the policy variable in a resource). */
function applies(statement: Statement, request: Request): boolean {
  const ws = request.ws ?? 'default';
  const actions = evaluatedActions(statement);
  if (!actions.some((action) => globMatches(action.toLowerCase(), request.action.toLowerCase()))) return false;
  if (![statement.Resource].flat().some((element) => globMatches(
    render(element).replaceAll(`\${${WS_TAG}}`, ws), request.arn))) return false;
  if (statement.Condition !== undefined) return tagConditionHolds(statement, ws, request.action);
  return true;
}

const TagConditionSchema = z.object({ StringEquals: z.object({ [WS_TAG]: z.union([z.string(), z.array(z.string())]) })
  .strict() }).strict();

/** A condition on the session's `ws` tag alone holds for `ws`; any other condition is refused, not guessed. */
function tagConditionHolds(statement: Statement, ws: string, action: string): boolean {
  const parsed = TagConditionSchema.safeParse(statement.Condition);
  if (!parsed.success) {
    throw new Error(`the evaluation does not model ${statement.Sid ?? 'a statement'}'s condition for ${action}`);
  }
  return [parsed.data.StringEquals[WS_TAG]].flat().includes(ws);
}

/** IAM's answer for one policy: allowed by an Allow that applies and no Deny that applies; the Denies' sids. */
function evaluate(statements: readonly Statement[], request: Request): { allowed: boolean; deniedBy: string[] } {
  const reaching = statements.filter((statement) => applies(statement, request));
  const deniedBy = reaching.filter((statement) => statement.Effect === 'Deny').map((statement) => statement.Sid ?? '?');
  return { allowed: reaching.some((statement) => (statement.Effect ?? 'Allow') === 'Allow') && deniedBy.length === 0,
    deniedBy };
}

/** A session's answer: its role's and (when it has one) its session policy's, both. */
function sessionMay(role: readonly Statement[], session: readonly Statement[] | null, request: Request): boolean {
  return evaluate(role, request).allowed && (session === null || evaluate(session, request).allowed);
}

let synthesized: Template | undefined;
/** The runtime with the fixer on Kiro (the key's read granted to its role alone, engineering-kiro.ts). */
const template = (): Template => (synthesized ??= runtimeStack(
  { engineeringAgents: 'true', engineeringHarness: 'kiro:fixer' }).template);

describe('only a Kiro session reads the Kiro key', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it("a Kiro session of the fixer's role may read it, a native session of the same role may not", () => {
    const fixer = roleStatements(template(), 'EngineeringAgentFixerRole');
    expect([sessionMay(fixer, null, READ_KEY), sessionMay(fixer, NATIVE_SESSION_POLICY.Statement, READ_KEY),
      evaluate(NATIVE_SESSION_POLICY.Statement, READ_KEY).deniedBy]).toStrictEqual([true, false, ['NoKiroKeyOnNative']]);
  });

  it("a native session keeps every other grant of its role: the policy denies the key's read alone", () => {
    const fixer = roleStatements(template(), 'EngineeringAgentFixerRole');
    // Each action the role is granted, on each resource of its own statement: the session policy denies the key's
    // read and nothing else.
    const denied = fixer.filter((statement) => (statement.Effect ?? 'Allow') === 'Allow').flatMap((statement) =>
      [statement.Action ?? []].flat().map(String).flatMap((action) => [statement.Resource].flat().flatMap((element) => {
        const request = { action, arn: render(element) };
        return evaluate(NATIVE_SESSION_POLICY.Statement, request).allowed ? [] : [`${statement.Sid ?? '?'} ${action}`];
      })));
    expect(denied).toStrictEqual(['KiroApiKey ssm:GetParameter', 'KiroApiKeyOwnWorkspace ssm:GetParameter']);
  });

  it("a workspace's Kiro session reads its own workspace's key alone, never another's or the deployment's (W5b)", () => {
    const fixer = roleStatements(template(), 'EngineeringAgentFixerRole');
    expect([sessionMay(fixer, null, readWorkspaceKey(WS_A, WS_A)), sessionMay(fixer, null, readWorkspaceKey(WS_B, WS_A)),
      sessionMay(fixer, null, { ...READ_KEY, ws: WS_A }), sessionMay(fixer, null, READ_KEY),
      sessionMay(fixer, NATIVE_SESSION_POLICY.Statement, readWorkspaceKey(WS_A, WS_A))])
      .toStrictEqual([true, false, false, true, false]);
  });

  it('a role not on Kiro reads it in no session, its policy or none', () => {
    const hunter = roleStatements(template(), 'EngineeringAgentHunterRole');
    expect([sessionMay(hunter, null, READ_KEY), sessionMay(hunter, NATIVE_SESSION_POLICY.Statement, READ_KEY)])
      .toStrictEqual([false, false]);
  });

  it("denies every read of the key's parameter, prefixed or not, and no other parameter", () => {
    const [, deny] = NATIVE_SESSION_POLICY.Statement;
    const reads = (name: string) => ['ssm:GetParameter', 'ssm:GetParameters', 'ssm:GetParametersByPath',
      'ssm:GetParameterHistory'].map((action) => evaluate(NATIVE_SESSION_POLICY.Statement,
      { action, arn: `arn:aws:ssm:eu-west-1:222222222222:parameter/${name}` }).allowed);
    expect([deny?.Effect, reads('voc/engineering-kiro/api-key'), reads('b-voc/engineering-kiro/api-key'),
      reads('voc/engineering/connection/conn-1')]).toStrictEqual([
      'Deny', [false, false, false, false], [false, false, false, false], [true, true, true, true]]);
  });
});
