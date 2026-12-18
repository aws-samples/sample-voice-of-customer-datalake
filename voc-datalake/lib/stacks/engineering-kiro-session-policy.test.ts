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
 * NotResource is refused, not guessed (as retention-policy-evaluation.test.ts refuses what it does not model).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import type { Template } from 'aws-cdk-lib/assertions';
import { Match } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { RawIamStatementSchema, globMatches } from '../test-support/iam-statements';
import { runtimeStack } from '../test-support/engineering-runtime-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

type Statement = z.infer<typeof RawIamStatementSchema>;

const PolicyDocumentSchema = z.object({ Statement: z.array(RawIamStatementSchema) });
const PolicyResourceSchema = z.object({ Properties: z.object({ PolicyDocument: PolicyDocumentSchema }) });

/** The launcher's native session policy, as its JSON copy holds it. */
const NATIVE_SESSION_POLICY = PolicyDocumentSchema.parse(JSON.parse(readFileSync(
  join(__dirname, '../../lambda/engineering/runtime/native_session_policy.json'), 'utf8')));

/** One request: an action on one resource's ARN. */
interface Request { readonly action: string; readonly arn: string }

const READ_KEY: Request = {
  action: 'ssm:GetParameter', arn: 'arn:aws:ssm:us-east-1:111111111111:parameter/voc/engineering-kiro/api-key',
};

/** The test stack's own pseudo parameters (engineering-runtime-fixture.ts `runtimeStack`). */
const PSEUDO: Readonly<Record<string, string>> = {
  'AWS::Partition': 'aws', 'AWS::Region': 'us-east-1', 'AWS::AccountId': '111111111111', 'AWS::URLSuffix': 'amazonaws.com',
};
const JoinSchema = z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) });
const RefSchema = z.object({ Ref: z.string() });

/** A resource element as an ARN: a string as it is, a `Fn::Join` joined with the pseudo parameters rendered. */
function render(element: unknown): string {
  if (typeof element === 'string') return element;
  const joined = JoinSchema.safeParse(element);
  if (!joined.success) return 'TOKEN';
  const [separator, parts] = joined.data['Fn::Join'];
  return parts.map((part) => {
    if (typeof part === 'string') return part;
    const ref = RefSchema.safeParse(part);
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


/** Whether `statement` reaches `request`; a condition on one that does is refused (the module docstring). */
function applies(statement: Statement, request: Request): boolean {
  if (statement.NotAction !== undefined || statement.NotResource !== undefined) {
    throw new Error(`the evaluation does not model NotAction or NotResource (${statement.Sid ?? 'a statement'})`);
  }
  const actions = [statement.Action ?? []].flat().map(String);
  if (!actions.some((action) => globMatches(action.toLowerCase(), request.action.toLowerCase()))) return false;
  if (![statement.Resource].flat().some((element) => globMatches(render(element), request.arn))) return false;
  if (statement.Condition !== undefined) {
    throw new Error(`the evaluation does not model ${statement.Sid ?? 'a statement'}'s condition for ${request.action}`);
  }
  return true;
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
    expect(denied).toStrictEqual(['KiroApiKey ssm:GetParameter']);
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
