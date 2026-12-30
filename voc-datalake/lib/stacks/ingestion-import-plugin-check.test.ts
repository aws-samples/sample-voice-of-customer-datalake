/**
 * VocIngestionStack: the S3-triggered ingestor (s3_import) reads whether a run's workspace has the plugin on
 * (8.00.00; ingestion-import-plugin-check.ts): GetItem on voc-workspaces, its own plugin's `PLUGIN#` partition alone
 * and the row's key alone; no other ingestor gains it.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { type ConditionedStatement, allowedWithConditions } from '../test-support/iam-statements';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { findWorkerFunction } from '../test-support/worker-function';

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

  it("lets the s3_import ingestor read its own plugin row's key, and nothing else of it", () => {
    const reads = pluginRowReads(template, 'voc-ingestor-s3_import');
    expect(reads.map((statement) => statement.actions)).toStrictEqual([['dynamodb:GetItem']]);
    const conditions = JSON.stringify(reads.map((statement) => statement.condition));
    expect(['"PLUGIN#s3_import"', '"pk"', '"sk"'].filter((part) => !conditions.includes(part))).toStrictEqual([]);
    expect(conditions).not.toContain('PLUGIN#*');
  });

  it('grants no other ingestor a plugin row read', () => {
    expect(pluginRowReads(template, 'voc-ingestor-webscraper')).toStrictEqual([]);
  });
});
