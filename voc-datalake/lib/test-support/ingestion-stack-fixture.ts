/**
 * Test support: VocIngestionStack synthesized against throwaway dependency
 * tables, buckets and key — shared by the ingestion-stack and DLQ-alarm suites.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as kms from 'aws-cdk-lib/aws-kms';

import { VocIngestionStack } from '../stacks/ingestion-stack';
import { applyAppAspects } from '../utils/app-aspects';
import { pkSkTable } from './api-stack-fixture';
import { fixtureBucket, fixtureRealtime } from './fixture-resources';
import { sharedJson } from './synth-cache';
import { SYNTH_ACCOUNT, SYNTH_REGION, committedFeatureFlags } from './synth-app';

/** The stack with `enabledSources` switched on (none by default: no scheduled plugin), optionally prefixed. */
export function synthIngestionTemplate(
  enabledSources: string[] = [], context: Record<string, unknown> = {}, deploymentPrefix?: string, region = SYNTH_REGION,
): Template {
  return synthIngestionStacks(enabledSources, context, undefined, deploymentPrefix, region).ingestion;
}

/** The ingestion template and the dependency stack's (whose key policy the inbox extends), synthesized once per run
 *  for these arguments and shared by every file (synth-cache.ts). */
export function synthIngestionStacks(
  enabledSources: string[] = [], context: Record<string, unknown> = {}, frontendDomain = 'app.example.invalid',
  deploymentPrefix?: string, region = SYNTH_REGION,
): { ingestion: Template; deps: Template } {
  const build = () => buildIngestionStacks(enabledSources, context, frontendDomain, deploymentPrefix, region);
  const read = sharedJson('ingestion-stack', { enabledSources, context, frontendDomain, deploymentPrefix, region }, () => {
    const { ingestion, deps } = build();
    return { ingestion: ingestion.toJSON(), deps: deps.toJSON() };
  });
  return read === undefined ? build() : { ingestion: Template.fromJSON(read('ingestion')), deps: Template.fromJSON(read('deps')) };
}

function buildIngestionStacks(
  enabledSources: string[], context: Record<string, unknown>, frontendDomain: string, deploymentPrefix: string | undefined,
  region: string,
): { ingestion: Template; deps: Template } {
  const env = { account: SYNTH_ACCOUNT, region };
  const app = new cdk.App({
    context: { ...committedFeatureFlags(), 'aws:cdk:bundling-stacks': [], ...context },
  });
  const deps = new cdk.Stack(app, 'Deps', { env });
  const aggregatesTable = pkSkTable(deps, 'Aggregates');
  const stack = new VocIngestionStack(app, 'Ingestion', {
    env,
    deploymentPrefix,
    watermarksTable: pkSkTable(deps, 'Watermarks'),
    aggregatesTable,
    workspacesTable: pkSkTable(deps, 'Workspaces'),
    idempotencyTable: pkSkTable(deps, 'Idempotency'),
    rawDataBucket: fixtureBucket(deps, 'RawData'),
    accessLogsBucket: fixtureBucket(deps, 'AccessLogs'),
    kmsKey: new kms.Key(deps, 'Key'),
    config: { brandName: 'Test', enabledSources },
    frontendDomain,
    realtime: fixtureRealtime(deps),
  });
  // The rewrites bin/voc-datalake.ts applies, so these suites assert the template that deploys.
  applyAppAspects(app, { auditRowTables: { aggregatesTable } });
  return { ingestion: Template.fromStack(stack), deps: Template.fromStack(deps) };
}
