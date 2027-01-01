/**
 * Test support for the engineering agents' suites (engineering-broker.test.ts, engineering-bus.test.ts): the
 * Processing stack synthesized per context once per suite, a function's role, and the statements of its policies.
 */
import { beforeAll, expect } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { coreStatementsOfRole } from './core-held-policies';
import { synthProcessingTemplate } from './processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from './synth-app';

const StatementSchema = z.looseObject({
  Action: z.union([z.string(), z.array(z.string())]),
  Resource: z.unknown().optional(),
});
const PolicySchema = z.object({
  Properties: z.object({
    Roles: z.array(z.unknown()),
    PolicyDocument: z.object({ Statement: z.array(StatementSchema) }),
  }),
});

type Statement = z.infer<typeof StatementSchema>;

/** `voc-eng-{role}-<account>-<region>`, as the agent role names' pattern renders in a template. */
export const AGENT_ROLE_NAME_PATTERN_JOIN = {
  'Fn::Join': ['', ['voc-eng-{role}-', { Ref: 'AWS::AccountId' }, '-', { Ref: 'AWS::Region' }]],
};

/**
 * The context that leaves the engineering agents out (`-c engineeringAgents=false`): they deploy by default, so a
 * suite that asserts what a synth WITHOUT them holds names this context, never `{}`.
 */
export const ENGINEERING_OFF: Readonly<Record<string, unknown>> = Object.freeze({ engineeringAgents: false });

/** Synthesizes the Processing stack once per context (in the suite's beforeAll); returns the getter. */
export function processingSynths<K extends string>(contexts: Readonly<Record<K, Record<string, unknown>>>): (key: K) => Template {
  return synthesizedOnce(Object.entries<Record<string, unknown>>(contexts)
    .map(([key, context]) => [key, () => synthProcessingTemplate({ context })]));
}

/** The templates of `factories` synthesized in the suite's beforeAll, and the getter of one by its key. */
function synthesizedOnce<K extends string>(factories: ReadonlyArray<readonly [string, () => Template]>): (key: K) => Template {
  const synthesized = new Map<string, Template>();
  beforeAll(() => {
    for (const [key, synth] of factories) synthesized.set(key, synth());
  }, SYNTH_TIMEOUT_MS * factories.length);
  return (key) => {
    const template = synthesized.get(key);
    if (!template) throw new Error(`${key} was not synthesized`);
    return template;
  };
}

/** The logical ids of the functions whose physical name holds `name`. */
export function functionIds(template: Template, name: string): string[] {
  return Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([, resource]) => JSON.stringify(resource.Properties?.FunctionName ?? '').includes(name))
    .map(([id]) => id);
}

/** The resource-based permissions (`AWS::Lambda::Permission`) that name the function `fnId`. */
export function permissionsNaming(template: Template, fnId: string): unknown[] {
  return Object.values(template.findResources('AWS::Lambda::Permission'))
    .filter((permission) => JSON.stringify(permission.Properties).includes(fnId));
}

/** The logical id of the role of the function `fnId`. */
export function functionRoleId(template: Template, fnId: string): string {
  const role = JSON.stringify(template.findResources('AWS::Lambda::Function')[fnId]?.Properties?.Role);
  const roleId = /"Fn::GetAtt":\["([^"]+)","Arn"\]/.exec(role)?.[1];
  expect(roleId).toBeDefined();
  return roleId ?? '';
}

/** Every statement of the policies attached to the role of the function `fnId`: its inline ones and (8.00.00, stream
 *  A5) its VocCoreStack writes policy's (lib/stacks/engineering-core-writes.ts, core-held-policies.ts). */
export function functionStatements(template: Template, fnId: string): Statement[] {
  const roleId = functionRoleId(template, fnId);
  return Object.values(template.findResources('AWS::IAM::Policy'))
    .map((policy) => PolicySchema.parse(policy).Properties)
    .filter((policy) => JSON.stringify(policy.Roles).includes(`"${roleId}"`))
    .flatMap((policy) => policy.PolicyDocument.Statement)
    .concat(coreStatementsOfRole(template, roleId).map((statement) => StatementSchema.parse(statement)));
}

/** The auth types of the function URLs that target the function `fnId`. */
export function functionUrlAuthTypes(template: Template, fnId: string): unknown[] {
  return Object.values(template.findResources('AWS::Lambda::Url'))
    .filter((url) => JSON.stringify(url.Properties?.TargetFunctionArn).includes(`"${fnId}"`))
    .map((url) => url.Properties?.AuthType);
}

/** The logical ids of `role`'s IAM policies (its construct path matched as a pattern) that hold `statement` (its fields
 * matched as given): its inline policies and the managed ones CDK moves a long one's overflow into
 * (`<role>OverflowPolicy<n>`, attached by the same `Roles`), which are the role's permissions just the same. */
export function policiesWithStatement(template: Template, role: string, statement: Record<string, unknown>): string[] {
  const holding = {
    Properties: {
      Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(role) }]),
      PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike(statement)]) }),
    },
  };
  return [...Object.keys(template.findResources('AWS::IAM::Policy', holding)),
    ...Object.keys(template.findResources('AWS::IAM::ManagedPolicy', holding))];
}
