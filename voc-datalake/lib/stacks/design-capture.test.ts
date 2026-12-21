/**
 * voc-design-capture (lib/stacks/design-capture.ts): the live-website design worker in
 * VocIngestionStack, its least-privilege role, and the settings API's way to start it.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { apiTemplate, apiTemplatePrefixed, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { itemAt } from '../test-support/guards';
import { byCodeUnit } from '../utils/compare';
import { SYNTH_REGION, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { claudeRoleGrantOf, missingModelGrants } from '../test-support/bedrock-grants';
import { ALLOWED_MODEL_IDS, MODEL_CHECK_PARTITION, MODEL_DEFAULT_PARTITION } from '../utils/model-allowlist';
import { PY_LAMBDA_ASSET_EXCLUDES, rootPluginAssetExcludes } from '../utils/lambda-asset-excludes';
import {
  DESIGN_CAPTURE_MEMORY_MB, DESIGN_CAPTURE_TIMEOUT, DESIGN_ICONS_PREFIX, DESIGN_SYSTEM_PARTITION, LOGO_PREVIEW_PREFIX,
  MODEL_SETTINGS_PARTITION, WORKSPACE_DESIGN_SYSTEM_PARTITION,
} from './design-capture';
import { BROWSER_SESSION_ACTIONS, BROWSER_STREAM_ACTION } from './ingestion-roles';

const FunctionSchema = z.object({
  Properties: z.object({
    FunctionName: z.unknown(),
    Handler: z.string(),
    Timeout: z.number(),
    MemorySize: z.number(),
    Layers: z.array(z.unknown()),
    Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }),
  }),
});
const InvokeConfigSchema = z.object({
  Properties: z.object({ MaximumRetryAttempts: z.number(), MaximumEventAgeInSeconds: z.number() }),
});

function captureFunction(template: Template): z.infer<typeof FunctionSchema>['Properties'] {
  const found = Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => id.startsWith('DesignCapture'))
    .map(([, resource]) => FunctionSchema.parse(resource).Properties);
  expect(found, 'exactly one design-capture function').toHaveLength(1);
  return itemAt(found, 0);
}

function serviceEnvironmentOf(template: Template): Record<string, unknown> {
  return captureFunction(template).Environment.Variables;
}

describe('voc-design-capture in VocIngestionStack', () => {
  let template: Template;
  beforeAll(() => {
    template = synthIngestionTemplate();
  }, SYNTH_TIMEOUT_MS);

  it('is created even with no plugin enabled, named and handled as the settings API expects', () => {
    const fn = captureFunction(template);
    expect(fn.Handler).toBe('capture_handler.lambda_handler');
    expect(JSON.stringify(fn.FunctionName)).toContain('voc-design-capture-');
    expect(JSON.stringify(fn.Layers)).toContain('IngestionDepsLayer');
  });

  it('runs at most five minutes with its memory', () => {
    const fn = captureFunction(template);
    expect([fn.Timeout, fn.MemorySize]).toStrictEqual([DESIGN_CAPTURE_TIMEOUT.toSeconds(), DESIGN_CAPTURE_MEMORY_MB]);
    expect(fn.Timeout).toBeLessThanOrEqual(300);
  });

  it('is never retried by Lambda (a retry would open another billed browser session)', () => {
    const configs = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .map((resource) => InvokeConfigSchema.parse(resource).Properties);
    expect(configs).toContainEqual({ MaximumRetryAttempts: 0, MaximumEventAgeInSeconds: 3600 });
  });

  const statements = () => policyStatementsOf(template, 'DesignCaptureRole');

  it('may drive only the AWS-managed browser of the region', () => {
    const agentcore = statements().filter((s) => s.actions.some((a) => a.startsWith('bedrock-agentcore:')));
    expect(agentcore.map((s) => [s.actions, s.resource])).toStrictEqual([
      [BROWSER_SESSION_ACTIONS, JSON.stringify(`arn:aws:bedrock-agentcore:${SYNTH_REGION}:aws:browser/aws.browser.v1`)],
      [[BROWSER_STREAM_ACTION], '"*"'],
    ]);
  });

  // The status read of voc-workspaces (grantWorkspaceStatusRead) is told apart by its attribute condition.
  const isStatusRead = (s: { condition?: unknown }) =>
    String(JSON.stringify(s.condition)).includes('dynamodb:Attributes');

  it('reads a workspace\'s META status only on voc-workspaces, and is told the table (7.341.00)', () => {
    const status = statements().filter(isStatusRead);
    expect(status.map((s) => s.actions)).toStrictEqual([['dynamodb:GetItem']]);
    expect(JSON.stringify(status[0]?.condition)).toContain('"dynamodb:Attributes":["pk","sk","status"]');
    expect(serviceEnvironmentOf(template).WORKSPACES_TABLE).toBeDefined();
  });

  it('reads and writes only the design-system rows, the deployment\'s and one workspace\'s (plus the model picks)', () => {
    const dynamo = statements().filter((s) => s.actions.some((a) => a.startsWith('dynamodb:')) && !isStatusRead(s));
    const workspace = `WS#ws_${'?'.repeat(26)}#SETTINGS#design_system`;
    expect(WORKSPACE_DESIGN_SYSTEM_PARTITION).toBe(workspace);
    expect(dynamo.map((s) => [s.actions, s.condition])).toStrictEqual([
      [['dynamodb:GetItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
        DESIGN_SYSTEM_PARTITION, workspace, MODEL_SETTINGS_PARTITION, MODEL_DEFAULT_PARTITION, MODEL_CHECK_PARTITION] } }],
      [['dynamodb:UpdateItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
        DESIGN_SYSTEM_PARTITION, workspace] } }],
    ]);
  });

  it("may PUT a workspace's reference preview and icons under one workspace id only (part 2b)", () => {
    const [put] = statements().filter((s) => s.actions.some((a) => a.startsWith('s3:')));
    const design = `ws/ws_${'?'.repeat(26)}/company-context/design/`;
    // Every object path the put names, exactly (the deployment's two and one workspace id's two; never a whole prefix).
    const paths = [...JSON.stringify(put?.resource).matchAll(/\/([a-z][^"\\]*)/g)].map((match) => match[1] ?? '');
    expect(paths.filter((path) => path.includes('company-context')).sort(byCodeUnit)).toStrictEqual([
      `${DESIGN_ICONS_PREFIX}*`, `${LOGO_PREVIEW_PREFIX}*`, `${design}icons_*`, `${design}logo_preview_*`,
    ].sort(byCodeUnit));
  });

  it('invokes allowlisted models only and touches no secret, queue or other function', () => {
    const actions = statements().flatMap((s) => s.actions);
    const grant = claudeRoleGrantOf('Ingestion', template.toJSON(), 'DesignCaptureRole');
    expect(missingModelGrants([grant], ALLOWED_MODEL_IDS, 'global')).toStrictEqual([]);
    expect(grant.statements.flatMap((s) => s.resources).filter((arn) => arn.includes('*'))).toStrictEqual([]);
    expect(actions.filter((a) => /^(secretsmanager|sqs|lambda):/.test(a))).toStrictEqual([]);
  });

  it('may only PUT the logo-preview and copied-icon objects in S3 (no read, no delete, no other prefix)', () => {
    const s3Statements = statements().filter((s) => s.actions.some((a) => a.startsWith('s3:')));
    expect(s3Statements.map((s) => s.actions)).toStrictEqual([['s3:PutObject']]);
    expect(itemAt(s3Statements, 0).resource).toContain(`/${LOGO_PREVIEW_PREFIX}*`);
    expect(itemAt(s3Statements, 0).resource).toContain(`/${DESIGN_ICONS_PREFIX}*`);
    expect(itemAt(s3Statements, 0).resource).not.toContain('/company-context/*');
  });

  it('is told the raw bucket it writes to', () => {
    expect(serviceEnvironmentOf(template).RAW_DATA_BUCKET).toBeDefined();
  });

  it('keeps its tree out of every other Lambda bundle', () => {
    expect(PY_LAMBDA_ASSET_EXCLUDES).toContain('/design_capture/');
    expect(rootPluginAssetExcludes('webscraper', ['webscraper'])).toContain('/lambda/design_capture/');
  });
});

describe('the settings API starts voc-design-capture', () => {
  it('names it in DESIGN_CAPTURE_FUNCTION, prefix-aware like the ingestion stack', () => {
    expect(JSON.stringify(serviceEnvironment(apiTemplate(), 'voc-settings-api').DESIGN_CAPTURE_FUNCTION))
      .toContain('voc-design-capture-');
    expect(JSON.stringify(serviceEnvironment(apiTemplatePrefixed(), 'voc-settings-api').DESIGN_CAPTURE_FUNCTION))
      .toContain('b-voc-design-capture-');
  }, SYNTH_TIMEOUT_MS);
});
