/**
 * voc-projects' TTL across the WHOLE app (8.00.00, G123, lib/utils/projects-ttl.ts and projects-ttl-detect.ts): on by
 * default for a new deployment, off for an existing one until it deploys `-c enableProjectsTtl=true`, and kept by its
 * deployed record afterwards. The reads go through bin/ as the CDK CLI runs it, answered by a fake (synth-app.ts
 * `deployedRead`): no test calls AWS. The default synth (outside the CLI, so nothing read and the TTL built off) is
 * pinned byte-for-byte by app-baseline.test.ts.
 */
import { Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import {
  cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead, type SynthResult,
} from './test-support/synth-app';

afterAll(cleanupAssemblyDirs);

const PropertiesSchema = z.object({ Properties: z.record(z.string(), z.unknown()) });
const TtlRecordSchema = z.object({ Name: z.literal('/voc/projects/ttl'), Value: z.string() });

/** Each resource of `type` in `stack` whose logical id starts with `prefix`: its properties. */
function propertiesOf(synthed: SynthResult, stack: string, type: string, prefix = ''): Record<string, unknown>[] {
  return Object.entries(Template.fromJSON(synthed.template(stack)).findResources(type))
    .filter(([id]) => id.startsWith(prefix)).map(([, resource]) => PropertiesSchema.parse(resource).Properties);
}

/** What the synth built for the TTL: the projects table's TTL and stream, the audit function, the deployed record. */
function ttlBuilt(synthed: SynthResult) {
  const [table] = propertiesOf(synthed, 'VocCoreStack', 'AWS::DynamoDB::Table', 'ProjectsTable');
  return {
    ttl: table?.TimeToLiveSpecification,
    stream: table?.StreamSpecification,
    audit: propertiesOf(synthed, 'VocProcessingStack', 'AWS::Lambda::Function', 'ProjectsTtlAudit').length > 0,
    record: propertiesOf(synthed, 'VocCoreStack', 'AWS::SSM::Parameter')
      .map((properties) => TtlRecordSchema.safeParse(properties)).filter((parsed) => parsed.success)
      .map(({ data }) => data.Value),
  };
}

const ON = { ttl: { AttributeName: 'ttl', Enabled: true }, stream: { StreamViewType: 'KEYS_ONLY' }, audit: true,
  record: ['true'] };
const OFF = { ttl: undefined, stream: undefined, audit: false, record: ['false'] };

/** VocCoreStack's info lines that name the TTL. */
const ttlNotices = (synthed: SynthResult): string[] => synthed.annotations
  .filter(({ stack, type, data }) => stack === 'VocCoreStack' && type === 'aws:cdk:info' &&
    data.startsWith('enableProjectsTtl is off'))
  .map(({ data }) => data);

/** No deployed record of either switch, and VocCoreStack's read answering `stack`. */
const noRecords = (stack: 'new' | 'existing'): FakeDeployedRead => ({
  parameterName: '/voc/projects/workspaces-native', answer: { kind: 'not-found', account: 'deployment' },
  ...(stack === 'new' ? { stack: { kind: 'not-found' } } : {}),
});
/** voc-projects' TTL recorded `"true"` in the deployment's own account, the switch's record absent. */
const ttlRecordedOn: FakeDeployedRead = { parameterName: '/voc/projects/ttl',
  answer: { kind: 'value', value: 'true', account: 'deployment' } };

describe("voc-projects' TTL detected by bin/ when none is given (a fake read)", () => {
  it('turns it on for a new deployment, with its audit, and records "true" to keep it on', () => {
    const synthed = synthApp({}, undefined, { deployedRead: noRecords('new') });
    expect(ttlBuilt(synthed)).toStrictEqual(ON);
    expect(ttlNotices(synthed)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('keeps an existing deployment with no record off, records "false" and says how to turn it on', () => {
    const synthed = synthApp({}, undefined, { deployedRead: noRecords('existing') });
    expect(ttlBuilt(synthed)).toStrictEqual(OFF);
    expect(ttlNotices(synthed)).toStrictEqual([expect.stringContaining('run scripts/projects/scan_projects_ttl.py ' +
      'on the table, then deploy once with -c enableProjectsTtl=true')]);
  }, SYNTH_TIMEOUT_MS);

  it('keeps an existing deployment whose record says "true" on, with no -c', () => {
    expect(ttlBuilt(synthApp({}, undefined, { deployedRead: ttlRecordedOn }))).toStrictEqual(ON);
  }, SYNTH_TIMEOUT_MS);

  it('lets a -c decide over the detection: off on a new deployment', () => {
    expect(ttlBuilt(synthApp({ enableProjectsTtl: 'false' }, undefined, { deployedRead: noRecords('new') })))
      .toStrictEqual(OFF);
  }, SYNTH_TIMEOUT_MS);
});
