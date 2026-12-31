/**
 * VocIngestionStack: the S3-triggered ingestor (s3_import) reads whether a run's workspace has the plugin on
 * (8.00.00; ingestion-import-plugin-check.ts): a deployment-only plugin, so GetItem on voc-workspaces' `WS#*` held to
 * the `META`'s keys, status and trial (never a `PLUGIN#` row), and the deployment's enabled plugins in its
 * `ENABLED_SOURCES`; no other ingestor gains it.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { type ConditionedStatement, allowedWithConditions } from '../test-support/iam-statements';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { findWorkerFunction } from '../test-support/worker-function';

function pauseReads(template: Template, functionName: string): ConditionedStatement[] {
  const fn = findWorkerFunction(template, functionName);
  return allowedWithConditions(template, fn.Role['Fn::GetAtt'][0]).filter((statement) =>
    statement.actions.includes('dynamodb:GetItem') && JSON.stringify(statement.condition ?? null).includes('"trial"'));
}

function pluginRowReads(template: Template, functionName: string): ConditionedStatement[] {
  const fn = findWorkerFunction(template, functionName);
  return allowedWithConditions(template, fn.Role['Fn::GetAtt'][0]).filter((statement) =>
    statement.actions.includes('dynamodb:GetItem') && JSON.stringify(statement.condition ?? null).includes('PLUGIN#'));
}

describe('VocIngestionStack import plugin check', () => {
  let template: Template;

  beforeAll(() => {
    template = synthIngestionTemplate(['webscraper', 's3_import']);
  });

  it("lets the s3_import ingestor read a workspace META's keys, status and trial, and nothing else of it", () => {
    const reads = pauseReads(template, 'voc-ingestor-s3_import');
    expect(reads.map((statement) => statement.actions)).toStrictEqual([['dynamodb:GetItem']]);
    expect(reads.map((statement) => statement.condition)).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status', 'trial'] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    }]);
    expect(pluginRowReads(template, 'voc-ingestor-s3_import')).toStrictEqual([]);
  });

  it("names the deployment's enabled plugins in the s3_import ingestor's ENABLED_SOURCES", () => {
    const fn = findWorkerFunction(template, 'voc-ingestor-s3_import');
    expect(fn.Environment.Variables.ENABLED_SOURCES).toBe('["s3_import","webscraper"]');
  });

  it('grants no other ingestor the read', () => {
    expect(pauseReads(template, 'voc-ingestor-webscraper')).toStrictEqual([]);
  });
});
