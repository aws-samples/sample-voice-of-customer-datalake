/**
 * The engineering agents' kept stores taken back (8.00.00, core-engineering-stores.ts): with `-c engineeringKeptStores`
 * VocCoreStack imports the kept `voc-engineering` table and `voc-eng-workspace` bucket by name (and writes the bucket's
 * policy again) instead of creating them; without it, both are created as before.
 */
import * as cdk from 'aws-cdk-lib';
import { describe, expect, it } from 'vitest';

import { buildCoreStack, synthCoreTemplate } from '../test-support/core-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { engineeringKeptStores } from './core-engineering-stores';

const tableIds = (context: Record<string, unknown>): string[] => Object.keys(synthCoreTemplate(context)
  .findResources('AWS::DynamoDB::Table')).filter((id) => id.startsWith('EngineeringTable'));
const bucketIds = (context: Record<string, unknown>): string[] => Object.keys(synthCoreTemplate(context)
  .findResources('AWS::S3::Bucket')).filter((id) => id.startsWith('EngineeringWorkspaceBucket'));
const policies = (context: Record<string, unknown>): string[] => Object.values(synthCoreTemplate(context)
  .findResources('AWS::S3::BucketPolicy')).map((policy) => JSON.stringify(policy.Properties))
  .filter((text) => text.includes('DenyWorkspaceWritesWithoutIfNoneMatch'));

describe('-c engineeringKeptStores', () => {
  it('is off by default and refuses anything but true or false at synth', () => {
    expect(engineeringKeptStores(new cdk.App())).toBe(false);
    expect(engineeringKeptStores(new cdk.App({ context: { engineeringKeptStores: 'true' } }))).toBe(true);
    expect(() => engineeringKeptStores(new cdk.App({ context: { engineeringKeptStores: 'yes' } })))
      .toThrow(/engineeringKeptStores/);
  });
});

describe('the engineering stores in VocCoreStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('creates the table and the bucket, with its create-only policy, without the flag', () => {
    const context = { engineeringAgents: 'true' };
    expect([tableIds(context).length, bucketIds(context).length, policies(context).length]).toStrictEqual([1, 1, 1]);
  });

  it('creates neither with the flag, imports both by their names and writes the bucket\'s policy again', () => {
    const context = { engineeringAgents: 'true', engineeringKeptStores: 'true' };
    expect([tableIds(context), bucketIds(context)]).toStrictEqual([[], []]);
    const [policy = ''] = policies(context);
    expect(policies(context)).toHaveLength(1);
    // (TLS only and create-only writes, on the kept bucket by its name)
    expect([policy.includes('"aws:SecureTransport":"false"'), policy.includes('"s3:if-none-match":"true"'),
      policy.includes('voc-eng-workspace-')]).toStrictEqual([true, true, true]);
    const core = buildCoreStack(context);
    expect(cdk.Stack.of(core).resolve(core.engineeringTable?.tableName)).toMatchObject(
      { 'Fn::Join': ['', expect.arrayContaining(['voc-engineering-'])] });
  });

  it('does nothing without the engineering agents', () => {
    const context = { engineeringAgents: 'false', engineeringKeptStores: 'true' };
    expect([tableIds(context), bucketIds(context), policies(context)]).toStrictEqual([[], [], []]);
  });
});
