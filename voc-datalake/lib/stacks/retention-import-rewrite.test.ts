/**
 * @fileoverview 8.00.00 (G91, the owner's answer of 2026-12-28; TENETS.md D5): a workspace's S3 import originals are
 * rewritten through a role of their own (lib/stacks/retention-import-rewrite.ts). The worker's own role keeps its
 * Deny of every delete there; the rewrite role, assumable by the worker alone, reads, lists, puts and deletes versions
 * in one workspace id's import originals folder only, and the worker's environment names it to the Python
 * (lambda/jobs/retention/file_rewrite.py `REWRITE_ROLE_ENV`).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { allowedWithConditions, roleStatements, trustedPrincipals } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { REWRITE_ROLE_ENV, WORKSPACE_IMPORT_ORIGINALS } from './retention-import-rewrite';

const ORIGINALS = `ws/ws_${'?'.repeat(26)}/raw/s3_import/`;
const PYTHON = readFileSync(join(__dirname, '..', '..', 'lambda', 'jobs', 'retention', 'file_rewrite.py'), 'utf-8');
const RoleSchema = z.object({ Properties: z.object({ AssumeRolePolicyDocument: z.unknown() }) });
const GetAttSchema = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) });

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const rewriteRoleId = (): string => {
  const ids = Object.keys(template.findResources('AWS::IAM::Role'))
    .filter((id) => id.startsWith('RetentionWorkerImportRewriteRole'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
};
const workerRoleId = (): string => findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
const paths = (resource: string) => [...resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);

describe('voc-retention\'s rewrite role for a workspace\'s S3 import originals (8.00.00, G91)', () => {
  it('names the folder and the variable the Python reads (LOCKSTEP with file_rewrite.py)', () => {
    expect(WORKSPACE_IMPORT_ORIGINALS).toBe(ORIGINALS);
    expect(PYTHON).toContain(`REWRITE_ROLE_ENV: Final = '${REWRITE_ROLE_ENV}'`);
  });

  it('is assumable by the retention worker\'s role alone', () => {
    const role = RoleSchema.parse(template.findResources('AWS::IAM::Role')[rewriteRoleId()]);
    const principals = trustedPrincipals(role.Properties.AssumeRolePolicyDocument);
    expect(principals).toStrictEqual([JSON.stringify({ 'Fn::GetAtt': [workerRoleId(), 'Arn'] })]);
  });

  it('reads, puts and deletes versions in one workspace id\'s import originals only, lists only them, and decrypts', () => {
    const statements = roleStatements(template, rewriteRoleId());
    expect(statements.map((s) => [s.effect, s.actions, paths(s.resource)])).toStrictEqual([
      ['Allow', ['s3:GetObject', 's3:PutObject', 's3:DeleteObjectVersion'], [`${ORIGINALS}*`]],
      ['Allow', ['s3:ListBucketVersions'], []],
      ['Allow', ['kms:Decrypt', 'kms:GenerateDataKey'], []],
    ]);
    const listing = allowedWithConditions(template, rewriteRoleId())
      .filter((s) => s.actions.includes('s3:ListBucketVersions'));
    expect(listing.map((s) => s.condition)).toStrictEqual([{ StringLike: { 's3:prefix': `${ORIGINALS}*` } }]);
    expect(listing[0]?.resource).toContain('RawData');
  });

  it('is the worker\'s one role to assume, while the worker\'s own Deny of a delete there stays', () => {
    const worker = roleStatements(template, workerRoleId());
    const assumes = worker.filter((s) => s.actions.includes('sts:AssumeRole'));
    expect(assumes.map((s) => [s.effect, s.actions])).toStrictEqual([['Allow', ['sts:AssumeRole']]]);
    expect(GetAttSchema.parse(JSON.parse(assumes[0]?.resource ?? '{}'))['Fn::GetAtt'][0]).toBe(rewriteRoleId());
    const denied = worker.filter((s) => s.effect === 'Deny' && s.actions.includes('s3:DeleteObjectVersion'));
    expect(denied.map((s) => paths(s.resource))).toStrictEqual([[`${ORIGINALS}*`]]);
  });

  it('is named to the worker in its environment', () => {
    const variables = findWorkerFunction(template, 'voc-retention-').Environment.Variables;
    expect(variables[REWRITE_ROLE_ENV]).toStrictEqual({ 'Fn::GetAtt': [rewriteRoleId(), 'Arn'] });
  });
});
