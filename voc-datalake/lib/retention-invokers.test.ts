/**
 * Who may start `voc-retention`, the only role that deletes customer data (TENETS.md D1, D5): every identity policy of
 * the WHOLE app (the default synth and every free feature on) that allows `lambda:InvokeFunction` on it.
 *
 * The worker trusts its job row, so each invoker widens what can start an erasure. The list is pinned: a new invoker
 * fails here until it is added with its reason (the PR #606 review, cdk-02).
 * The reasons are with each entry of `EXPECTED`.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import { cleanupAssemblyDirs, synthApp, type SynthResult } from './test-support/synth-app';
import { TemplateResourcesSchema } from './test-support/template-resources';
import { byCodeUnit } from './utils/compare';
import { RETENTION_FUNCTION_BASE_NAME } from './utils/function-names';

const SHAPES = { default: synthApp(), allFeatures: synthApp({ ...ALL_FEATURES_CONTEXT }) };
afterAll(cleanupAssemblyDirs);

const StatementSchema = z.looseObject({
  Effect: z.string(), Action: z.union([z.string(), z.array(z.string())]).optional(), Resource: z.unknown().optional(),
});
const DocumentSchema = z.object({ Statement: z.array(StatementSchema) });
const RolesSchema = z.array(z.object({ Ref: z.string() })).optional();
type Statement = z.infer<typeof StatementSchema>;

/** A role's logical id without CDK's 8-hex hash suffix. */
const unhashed = (id: string): string => id.replace(/[0-9A-F]{8}$/, '');

/** Whether `statement` allows invoking voc-retention (by its deterministic name, the only way the stacks name it). */
function invokesRetention(statement: Statement): boolean {
  const actions = [statement.Action ?? []].flat();
  return statement.Effect === 'Allow' && actions.some((action) => action === 'lambda:InvokeFunction' || action === 'lambda:*')
    && JSON.stringify(statement.Resource ?? null).includes(`function:${RETENTION_FUNCTION_BASE_NAME}-`);
}

/** `<stack>/<role>` of each role a policy of `stack` that invokes voc-retention is attached to. */
function invokersIn(result: SynthResult, stack: string): string[] {
  const resources = TemplateResourcesSchema.parse(result.template(stack).Resources ?? {});
  return Object.entries(resources)
    .filter(([, resource]) => resource.Type === 'AWS::IAM::Policy' || resource.Type === 'AWS::IAM::ManagedPolicy')
    .filter(([, resource]) => DocumentSchema.parse(resource.Properties.PolicyDocument).Statement.some(invokesRetention))
    .flatMap(([id, resource]) => {
      const roles = RolesSchema.parse(resource.Properties.Roles) ?? [];
      return roles.length === 0 ? [`${stack}/${unhashed(id)} (unattached)`] : roles.map((role) => `${stack}/${unhashed(role.Ref)}`);
    });
}

/** Every such role of the app, sorted and once each. */
function retentionInvokers(result: SynthResult): string[] {
  return [...new Set(result.stackNames.flatMap((stack) => invokersIn(result, stack)))].sort(byCodeUnit);
}

describe('voc-retention\'s invokers', () => {
  it.each(Object.entries(SHAPES))('are exactly the five named roles (%s synth)', (_, result) => {
    expect(retentionInvokers(result)).toStrictEqual(EXPECTED);
  });
});

const EXPECTED: string[] = [
  // (8.00.00, G103) a participant's erasure by id (`DELETE /participants/people/{id}`, admins), held to `field: email`
  // and the `feature_requests` source by the code (shared/participant_supports.py), not by IAM.
  'VocApiStack/EngagementLambdaRole',
  // `POST /settings/erasure` (admins; docs/source-policies.md): the settings API and its assist twin, through their
  // VocCoreStack policy (an AWS::IAM::ManagedPolicy the role attaches by ARN, so no `Roles` here).
  'VocCoreStack/SettingsApiCorePolicy (unattached)',
  // (8.00.00) the processor: a source's PII silver rewrite (`RequestPiiSilverRewrite`, lib/stacks/processing-roles.ts).
  'VocProcessingStack/ProcessingLambdaRole',
  // The migration hold's schedule (EventBridge Scheduler's role: the worker on its own timer).
  'VocProcessingStack/RetentionWorkerMigrationHoldSchedulerRole',
  // The worker itself: it re-invokes itself before its timeout (a hand-over).
  'VocProcessingStack/RetentionWorkerRetentionRole',
];
