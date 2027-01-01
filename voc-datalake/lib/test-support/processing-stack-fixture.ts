/**
 * Test support: VocProcessingStack synthesized against throwaway dependency
 * tables, queue, key and bucket — shared by the processing-stack suites.
 *
 * `withIndexes` gives every table a `gsi1` index. That is load-bearing for IAM
 * assertions about Query: `Table.grant()` adds `<table>/index/*` only when the
 * table has an index, so without one a table-only and an index-reaching grant
 * synthesize identically.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as kms from 'aws-cdk-lib/aws-kms';

import { beforeAll, expect } from 'vitest';
import { z } from 'zod';

import { VocProcessingStack } from '../stacks/processing-stack-consolidated';
import { applyAppAspects } from '../utils/app-aspects';
import { addGsi1 } from './api-stack-fixture';
import { rememberCoreStack, rememberCoreTemplate } from './core-held-policies';
import { fixtureBucket, fixtureQueue, fixtureRealtime } from './fixture-resources';
import { itemAt, valueAt } from './guards';
import { sharedJson } from './synth-cache';
import { SYNTH_TIMEOUT_MS } from './synth-app';

/** How a suite varies the processing stack. */
interface ProcessingOptions {
  withIndexes?: boolean; context?: Record<string, unknown>; deploymentPrefix?: string;
  /** The deployment's plugins (pluginStatus); none by default. */
  enabledSources?: string[];
  /** A deployment on workspaces: VocIngestionStack hands over no shared plugin-credentials secret (8.00.00). */
  withoutSharedSecret?: boolean;
}

/** The stack's template, synthesized once per run for these options and shared by every file (synth-cache.ts), with
 *  its dependency stack's (`TestDeps`) recorded: that stack holds the engineering roles' VocCoreStack writes policies
 *  (8.00.00, stream A5: lib/stacks/engineering-core-writes.ts; core-held-policies.ts reads them). */
export function synthProcessingTemplate(options: ProcessingOptions = {}): Template {
  const read = sharedJson('processing-stack', options, () => {
    const { stack, deps } = buildProcessingStack(options);
    const processing = Template.fromStack(stack).toJSON();
    // The dependency stack's template from the assembly that synth just wrote (no second synth of the app).
    return { processing, core: cdk.Stage.of(stack)?.synth().getStackArtifact(deps.artifactId).template };
  });
  if (read === undefined) {
    const { stack, deps } = buildProcessingStack(options);
    const template = Template.fromStack(stack);
    rememberCoreStack(template, deps);
    return template;
  }
  const template = Template.fromJSON(read('processing'));
  rememberCoreTemplate(template, () => Template.fromJSON(read('core')));
  return template;
}

/** The default processing template, synthesized in a beforeAll of the calling suite (or describe block): the returned
 *  reader, called in a case, gives it (and throws when the beforeAll has not run). */
export function processingTemplateBeforeAll(): () => Template {
  const state: { template: Template | undefined } = { template: undefined };
  beforeAll(() => {
    state.template = synthProcessingTemplate();
  }, SYNTH_TIMEOUT_MS);
  return () => {
    if (!state.template) throw new Error('template not synthesized');
    return state.template;
  };
}

function buildProcessingStack(options: ProcessingOptions): { stack: VocProcessingStack; deps: cdk.Stack } {
  // Skip asset bundling (Docker) — template assertions only need structure.
  const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [], ...options.context } });
  const env = { account: '111111111111', region: 'us-east-1' };
  const deps = new cdk.Stack(app, 'TestDeps', { env });

  const makeTable = (id: string, props: Partial<dynamodb.TableProps> = {}) => {
    const table = new dynamodb.Table(deps, id, {
      partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
      ...props,
    });
    if (options.withIndexes) addGsi1(table);
    return table;
  };

  const tables = {
    feedbackTable: makeTable('Feedback', { stream: dynamodb.StreamViewType.NEW_AND_OLD_IMAGES }),
    aggregatesTable: makeTable('Aggregates'),
    projectsTable: makeTable('Projects'),
    jobsTable: makeTable('Jobs'),
    idempotencyTable: makeTable('Idempotency'),
    memoryTable: makeTable('Memory'),
    agentsTable: makeTable('Agents'),
    radarTable: makeTable('Radar'),
    featureRequestsTable: makeTable('FeatureRequests'),
    conversationsTable: makeTable('Conversations'),
    workspacesTable: makeTable('Workspaces'),
    watermarksTable: makeTable('Watermarks'),
    participantsTable: makeTable('Participants'),
    engineeringTable: makeTable('Engineering'),
  };
  const stack = new VocProcessingStack(app, 'TestProcessing', {
    env,
    deploymentPrefix: options.deploymentPrefix,
    ...tables,
    frontendDomainName: 'app.example.invalid',
    userPool: new cognito.UserPool(deps, 'UserPool'),
    realtime: fixtureRealtime(deps),
    processingQueue: fixtureQueue(deps, 'Queue'),
    kmsKey: new kms.Key(deps, 'Key'),
    rawDataBucket: fixtureBucket(deps, 'RawData'),
    s3ImportBucket: fixtureBucket(deps, 'S3Import'),
    engineeringWorkspaceBucket: fixtureBucket(deps, 'EngineeringWorkspace'),
    apiSecretsArn: options.withoutSharedSecret === true ? undefined : 'arn:aws:secretsmanager:us-east-1:111111111111:secret:voc',
    config: {
      brandName: 'TestBrand',
      primaryLanguage: 'en',
      enabledSources: options.enabledSources ?? [],
    },
  });
  // The rewrites bin/voc-datalake.ts applies, so these suites assert the template that deploys.
  applyAppAspects(app, { auditRowTables: tables });

  return { stack, deps };
}

const JoinedDefinitionSchema = z.object({ 'Fn::Join': z.tuple([z.unknown(), z.array(z.unknown())]) });

/**
 * The definition of the ONE state machine whose logical id starts with `logicalIdPrefix`, as
 * searchable JSON text: DefinitionString is an Fn::Join of string fragments and
 * Lambda ARN refs, and joining just the strings keeps exact `"key.$":"path"` pairs.
 */
export function stateMachineDefinition(template: Template, logicalIdPrefix: string): string {
  const machines = template.findResources('AWS::StepFunctions::StateMachine');
  const ids = Object.keys(machines).filter((id) => id.startsWith(logicalIdPrefix));
  expect(ids, `expected exactly one ${logicalIdPrefix}* state machine`).toHaveLength(1);
  const definition: unknown = valueAt(machines, itemAt(ids, 0)).Properties.DefinitionString;
  const joined = JoinedDefinitionSchema.safeParse(definition);
  if (joined.success) {
    return joined.data['Fn::Join'][1].filter((piece): piece is string => typeof piece === 'string').join('');
  }
  // A definition without refs synthesizes as a plain string.
  expect(typeof definition).toBe('string');
  return String(definition);
}

