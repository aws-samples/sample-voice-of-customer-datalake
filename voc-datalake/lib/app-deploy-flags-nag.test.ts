/**
 * The whole app (bin/voc-datalake.ts) synthesized with a real deployment's full flag set: every context switch a
 * deployment turns on at once, the hard delete and the engineering scope's workspace among them. cdk-nag 3 fails the
 * synth on an unacknowledged finding (synth-app.ts `SynthFailure`), so a synth that returns is one `cdk deploy` would
 * not stop on.
 *
 * 7.618.00: with these flags 7.617.00's grants took the workspace delete's role past CDK's inline policy size, and
 * CDK moved its KMS grant into `DeleteRole/OverflowPolicy1`, a managed policy the exact grants
 * (lib/utils/exact-grants.ts) did not rewrite, so its `kms:GenerateDataKey*` and `kms:ReEncrypt*` failed
 * `AwsSolutions-IAM5` and stopped the deploy. The suites before judged the all-features shape or the hard delete, never
 * both with the engineering workspace.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import { grantActions, GrantStatementSchema } from './test-support/exact-grant-statements';
import { cleanupAssemblyDirs, HARD_DELETE_BUILD, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { TemplateResourcesSchema } from './test-support/template-resources';
import { EXACT_ACTIONS } from './utils/exact-grants';

/** A deployment's flags (the context a `b-` deploy passes), with test values for its images and network. */
const DEPLOYMENT_FLAGS: Readonly<Record<string, unknown>> = {
  ...ALL_FEATURES_CONTEXT,
  deploymentPrefix: 'b',
  engineeringAgents: 'true',
  workspacesNative: 'true',
  engineeringWorkspace: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA',
  engineeringImages: `{"python":"sha256:${'a'.repeat(64)}"}`,
  engineeringAgentNetwork: '{"vpcId":"vpc-0123456789abcdef0","subnetIds":["subnet-0123456789abcdef0"]}',
  engineeringSupervisorAlarm: 'true',
  engineeringRunTokenCap: '3000000',
  voicePersonas: 'true',
  enableProjectsTtl: 'true',
  emailFrom: 'noreply@voc.example.com',
};

const DocumentSchema = z.object({ Statement: z.array(GrantStatementSchema) });

/** IAM's size limit of a managed policy's document, whitespace not counted. */
const MANAGED_POLICY_MAX = 6144;

/** A policy document's size as IAM counts it, each CloudFormation reference as a resolved ARN of 90 characters (the
 *  measure of processing-stack-retention.test.ts and app-engineering-workspace.test.ts). */
const resolvedSize = (document: unknown): number => JSON.stringify(document, (_key, value: unknown) =>
  value !== null && typeof value === 'object' && !Array.isArray(value)
    && Object.keys(value).some((key) => key.startsWith('Fn::') || key === 'Ref') ? 'a'.repeat(90) : value).length;

afterAll(cleanupAssemblyDirs);

describe('the app with a deployment\'s full flag set', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants', () => {
    const result = synthApp(DEPLOYMENT_FLAGS, undefined, HARD_DELETE_BUILD);
    const wildcards = new Set(Object.keys(EXACT_ACTIONS));
    const managed = result.stackNames.flatMap((stack) => Object.entries(TemplateResourcesSchema.parse(
      result.template(stack).Resources ?? {}))
      .filter(([, resource]) => resource.Type === 'AWS::IAM::ManagedPolicy')
      .map(([id, resource]) => ({ id: `${stack}/${id}`,
        statements: DocumentSchema.parse(resource.Properties.PolicyDocument).Statement })));
    // (the overflow the delete's role makes with these flags is among them: the case is not vacuous)
    expect(managed.some(({ id }) => /WorkspaceDeleteWorkerDeleteRoleOverflowPolicy\d+/.test(id))).toBe(true);
    expect(managed.filter(({ statements }) => statements.some((statement) => statement.Effect === 'Allow'
      && grantActions(statement).some((action) => wildcards.has(action)))).map(({ id }) => id)).toStrictEqual([]);
    // The rewrite adds the DynamoDB-only KMS statement CDK's split did not size: each managed policy stays within
    // IAM's 6,144 characters, every reference counted as a resolved ARN of 90.
    expect(managed.filter(({ statements }) => resolvedSize({ Version: '2012-10-17', Statement: statements })
      > MANAGED_POLICY_MAX).map(({ id }) => id)).toStrictEqual([]);
  });
});
