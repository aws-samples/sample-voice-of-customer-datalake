/**
 * VocIngestionStack: an S3-triggered ingestor (s3_import) hands a late upload to the workspace's delete (8.00.00,
 * G108; ingestion-late-uploads.ts): with the hard delete (on by default) it is told the job's name and its own role
 * may invoke exactly that function, by name; it still holds no delete in the import bucket; no other ingestor gains
 * either. Without the hard delete (`-c workspaceHardDelete=false`) nothing is granted or told.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { type NormalizedStatement, roleStatements } from '../test-support/iam-statements';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { findWorkerFunction } from '../test-support/worker-function';
import { LATE_UPLOAD_DELETE_ENV } from './ingestion-late-uploads';

const INGESTOR = 'voc-ingestor-s3_import';

function allowed(template: Template, functionName: string): NormalizedStatement[] {
  const fn = findWorkerFunction(template, functionName);
  return roleStatements(template, fn.Role['Fn::GetAtt'][0]).filter((statement) => statement.effect === 'Allow');
}

function invokeResources(template: Template, functionName: string): string[] {
  return allowed(template, functionName)
    .filter((statement) => statement.actions.includes('lambda:InvokeFunction'))
    .map((statement) => statement.resource);
}

function s3DeleteActions(template: Template, functionName: string): string[] {
  return allowed(template, functionName)
    .flatMap((statement) => statement.actions)
    .filter((action) => action.startsWith('s3:Delete') || action === 's3:*');
}

describe('VocIngestionStack late upload hand-off (hard delete on)', () => {
  let template: Template;

  beforeAll(() => {
    template = synthIngestionTemplate(['webscraper', 's3_import']);
  });

  it("tells the s3_import ingestor the delete job's name", () => {
    const env = findWorkerFunction(template, INGESTOR).Environment.Variables;
    expect(JSON.stringify(env[LATE_UPLOAD_DELETE_ENV])).toMatch(/voc-workspace-delete-/);
  });

  it('lets its role invoke exactly that function, and delete nothing in S3', () => {
    const resources = invokeResources(template, INGESTOR);
    expect(resources.filter((resource) => resource.includes('voc-workspace-delete-'))).toHaveLength(1);
    expect(resources.join(' ')).not.toContain('*');
    expect(s3DeleteActions(template, INGESTOR)).toStrictEqual([]);
  });

  it('grants and tells no other ingestor', () => {
    const webscraper = findWorkerFunction(template, 'voc-ingestor-webscraper');
    expect(LATE_UPLOAD_DELETE_ENV in webscraper.Environment.Variables).toBe(false);
    expect(invokeResources(template, 'voc-ingestor-webscraper').join(' ')).not.toContain('voc-workspace-delete-');
  });
});

describe('VocIngestionStack late upload hand-off (hard delete off)', () => {
  it('grants no invoke and sets no DELETE_FUNCTION', () => {
    const template = synthIngestionTemplate(['s3_import'], { workspaceHardDelete: false });
    expect(LATE_UPLOAD_DELETE_ENV in findWorkerFunction(template, INGESTOR).Environment.Variables).toBe(false);
    expect(invokeResources(template, INGESTOR).join(' ')).not.toContain('voc-workspace-delete-');
  });
});
