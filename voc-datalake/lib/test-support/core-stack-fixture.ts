/**
 * Synthesizes VocCoreStack alone, under cdk.json's committed feature flags (see
 * the CDK_FEATURE_FLAGS comment in core-stack.test.ts for why the flags matter).
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { expect } from 'vitest';
import { z } from 'zod';
import { VocCoreStack, type VocCoreStackProps } from '../stacks/core-stack';
import { applyAppAspects } from '../utils/app-aspects';
import { itemAt } from './guards';
import { sharedTemplate } from './shared-template';
import { SYNTH_ACCOUNT, SYNTH_REGION, committedFeatureFlags } from './synth-app';

/** The props a suite may give VocCoreStack, as bin/ does (the projects' switch). */
type CoreStackOptions = Pick<VocCoreStackProps, 'workspacesNative'>;

/** VocCoreStack alone, constructed but not synthesized (for suites that read the construct tree). */
export function buildCoreStack(
  context: Record<string, unknown> = {}, deploymentPrefix?: string, options: CoreStackOptions = {},
): VocCoreStack {
  // Skip asset bundling (Docker) — template assertions only need structure.
  const app = new cdk.App({
    context: {
      ...committedFeatureFlags(),
      'aws:cdk:bundling-stacks': [],
      skipFrontendBuildCheck: true,
      ...context,
    },
  });
  const stack = new VocCoreStack(app, 'TestCoreStack', {
    env: { account: SYNTH_ACCOUNT, region: SYNTH_REGION },
    deploymentPrefix,
    ...options,
  });
  // The rewrites bin/voc-datalake.ts applies, so these suites assert the template that deploys.
  applyAppAspects(app, { auditRowTables: stack });
  return stack;
}

/** VocCoreStack's template, synthesized once per run for these arguments and shared by every file (shared-template.ts). */
export function synthCoreTemplate(
  context: Record<string, unknown> = {}, deploymentPrefix?: string, options: CoreStackOptions = {},
): Template {
  return sharedTemplate('core-stack', { context, deploymentPrefix, options },
    () => Template.fromStack(buildCoreStack(context, deploymentPrefix, options)));
}

/**
 * The one S3 bucket whose logical id starts with `prefix`, as `[logicalId, resource]`.
 *
 * By logical id, not BucketName: names are built from `Aws.ACCOUNT_ID` / `Aws.REGION` and synthesize to an
 * `Fn::Join`. By PREFIX because CDK appends an address hash to the id. Counts before returning, so "no such
 * bucket" and "bucket present but malformed" surface as two distinct failures rather than one ZodError.
 */
export function bucketByLogicalIdPrefix(template: Template, prefix: string) {
  const found = Object.entries(template.findResources('AWS::S3::Bucket'))
    .filter(([logicalId]) => logicalId.startsWith(prefix));
  expect(found, `expected exactly one bucket named ${prefix}*`).toHaveLength(1);
  return itemAt(found, 0);
}

/** A distribution cache behavior: its path, origin and (for a private path) its trusted key groups. */
export const CacheBehaviorShape = {
  PathPattern: z.string(),
  TargetOriginId: z.string(),
  TrustedKeyGroups: z.array(z.unknown()).optional(),
};

/** {@link CacheBehaviorShape} as a schema (a suite `.extend`s it with the fields it reads). */
export const CacheBehaviorSchema = z.object(CacheBehaviorShape);

/** The properties every VocCoreStack DynamoDB table shares: on-demand billing, PITR, KMS encryption. */
export const EncryptedTableShape = {
  BillingMode: z.string(),
  PointInTimeRecoverySpecification: z.object({ PointInTimeRecoveryEnabled: z.boolean() }),
  SSESpecification: z.object({ SSEEnabled: z.boolean(), SSEType: z.string(), KMSMasterKeyId: z.unknown() }),
};
