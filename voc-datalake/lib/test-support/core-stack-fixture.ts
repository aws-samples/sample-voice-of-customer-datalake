/**
 * Synthesizes VocCoreStack alone, under cdk.json's committed feature flags (see
 * the CDK_FEATURE_FLAGS comment in core-stack.test.ts for why the flags matter).
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';
import { VocCoreStack, type VocCoreStackProps } from '../stacks/core-stack';
import { applyAppAspects } from '../utils/app-aspects';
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

export function synthCoreTemplate(
  context: Record<string, unknown> = {}, deploymentPrefix?: string, options: CoreStackOptions = {},
): Template {
  return Template.fromStack(buildCoreStack(context, deploymentPrefix, options));
}

/** A CloudFront cache behaviour as the frontend distribution synthesizes it: its path, origin and trusted key groups
 * (a suite `.extend`s it with the fields it reads). */
export const CacheBehaviorSchema = z.object({
  PathPattern: z.string(),
  TargetOriginId: z.string(),
  TrustedKeyGroups: z.array(z.unknown()).optional(),
});
