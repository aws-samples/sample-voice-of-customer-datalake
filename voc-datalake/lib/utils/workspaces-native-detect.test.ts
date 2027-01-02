/**
 * lib/utils/workspaces-native-detect.ts (8.00.00): the projects' switch detected when none is given, from the deployed
 * record and VocCoreStack's existence, with fake readers (no test calls AWS); a switch given keeps today's guard. The
 * reads' own mapping: deployed-record-read.test.ts; through bin/: app-workspaces-native.test.ts.
 */
import { describe, expect, it } from 'vitest';

import {
  coreStackExists, coreStackName, existingDeploymentNotice, resolveWorkspacesNative,
  type StackRead, type StackRequest, type SwitchReaders, type SwitchResolution,
} from './workspaces-native-detect';
import type { DeployedRead, DeployedRecordRequest, WorkspacesNativeAsk } from './workspaces-native';

const ACCOUNT = '111111111111';
const NOT_GIVEN: WorkspacesNativeAsk = { on: false, explicit: false, unrecorded: false };
/** bin/'s situation with no switch given, run by the CDK CLI with an account. */
const DETECTING: SwitchResolution = {
  ask: NOT_GIVEN, prefix: undefined, account: ACCOUNT, region: 'us-east-1', bootstrapQualifier: undefined,
  viaCli: true,
};
const NO_RECORD: DeployedRead = { kind: 'not-found', account: 'deployment' };
const RECORD_ON: DeployedRead = { kind: 'value', value: 'true', account: 'deployment' };
const EXISTING: StackRead = { kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' };

/** Readers answering `record` and `stack`, keeping what each was asked. */
function readers(record: DeployedRead, stack: StackRead = { kind: 'not-found' }):
  SwitchReaders & { asked: { records: DeployedRecordRequest[]; stacks: StackRequest[] } } {
  const asked = { records: new Array<DeployedRecordRequest>(), stacks: new Array<StackRequest>() };
  return {
    asked,
    record: (request) => {
      asked.records.push(request);
      return Promise.resolve(record);
    },
    stack: (request) => {
      asked.stacks.push(request);
      return Promise.resolve(stack);
    },
  };
}

describe('the switch detected when none is given', () => {
  it('turns it on for a new deployment: no record, and VocCoreStack not there', async () => {
    const fake = readers(NO_RECORD);
    await expect(resolveWorkspacesNative(DETECTING, fake)).resolves.toStrictEqual({ on: true });
    expect(fake.asked).toStrictEqual({
      records: [{ parameterName: '/voc/projects/workspaces-native', region: 'us-east-1', account: ACCOUNT,
        bootstrapParameterName: '/cdk-bootstrap/hnb659fds/version' }],
      stacks: [{ stackName: 'VocCoreStack', region: 'us-east-1', account: ACCOUNT }],
    });
  });

  it('keeps an existing deployment with no record off, with the info line naming the migration', async () => {
    await expect(resolveWorkspacesNative(DETECTING, readers(NO_RECORD, EXISTING))).resolves.toStrictEqual({
      on: false, notice: 'workspacesNative is off for the deployment without a prefix: VocCoreStack already exists ' +
        'in this account and region and SSM parameter /voc/projects/workspaces-native is absent, so its projects ' +
        'stay in the deployment scope, as before 8.00.00. The migration turns it on: docs/multi-workspace.md, "The ' +
        'migration into `default`" (#the-migration-into-default-3h-m0-to-m4).',
    });
  });

  it('keeps a deployment whose record says true on, without asking CloudFormation', async () => {
    const fake = readers(RECORD_ON, EXISTING);
    await expect(resolveWorkspacesNative(DETECTING, fake)).resolves.toStrictEqual({ on: true });
    expect(fake.asked.stacks).toStrictEqual([]);
  });

  it("reads a prefixed deployment's own record and stack, and names them in its notice", async () => {
    const fake = readers(NO_RECORD, EXISTING);
    const resolved = await resolveWorkspacesNative({ ...DETECTING, prefix: 'b', bootstrapQualifier: 'q1' }, fake);
    expect(fake.asked).toStrictEqual({
      records: [{ parameterName: '/b-voc/projects/workspaces-native', region: 'us-east-1', account: ACCOUNT,
        bootstrapParameterName: '/cdk-bootstrap/q1/version' }],
      stacks: [{ stackName: 'b-VocCoreStack', region: 'us-east-1', account: ACCOUNT }],
    });
    expect(resolved).toStrictEqual({ on: false, notice: existingDeploymentNotice('b') });
    expect(existingDeploymentNotice('b')).toContain('for the deployment with prefix b: b-VocCoreStack already exists ' +
      'in this account and region and SSM parameter /b-voc/projects/workspaces-native is absent');
  });

  it("names VocCoreStack as bin/'s stackId does, prefixed or not", () => {
    expect([coreStackName(undefined), coreStackName('team-a')]).toStrictEqual(['VocCoreStack', 'team-a-VocCoreStack']);
  });

  it('stops the synth when DescribeStacks fails, never guessing a new deployment', async () => {
    const failed: StackRead = { kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' };
    await expect(resolveWorkspacesNative(DETECTING, readers(NO_RECORD, failed))).rejects.toThrow(
      'The read of CloudFormation stack VocCoreStack, which tells a new deployment from an existing one for the ' +
      'deployment without a prefix, failed: ThrottlingException: slow. A synth given no -c workspacesNative and no ' +
      "record for this prefix reads it to decide the projects' switch (an existing deployment keeps it off), so it " +
      'stops here: retry once the error has passed (a throttle, the network); if it names a missing module, install ' +
      "the app's dependencies (npm ci in voc-datalake), then synthesize again.");
    const denied: StackRead = { kind: 'failed', error: 'AccessDenied: no', cause: 'denied' };
    await expect(resolveWorkspacesNative(DETECTING, readers(NO_RECORD, denied)))
      .rejects.toThrow('they lack cloudformation:DescribeStacks on it (grant it)');
    await expect(resolveWorkspacesNative(DETECTING, readers(NO_RECORD, { kind: 'no-credentials' })))
      .rejects.toThrow("could not run: the app's own AWS SDK found no usable credentials");
  });

  it("stops the synth when another account than the deployment's holds the stack", async () => {
    const other: StackRead = { kind: 'found', status: 'CREATE_COMPLETE', account: 'other' };
    await expect(resolveWorkspacesNative(DETECTING, readers(NO_RECORD, other)))
      .rejects.toThrow("was answered by another account than the deployment's");
  });

  it('stops the synth when the record read cannot be trusted, before any stack read', async () => {
    const fake = readers({ kind: 'not-found', account: 'unbootstrapped' });
    await expect(resolveWorkspacesNative(DETECTING, fake)).rejects.toThrow(new RegExp('found nothing, and nothing ' +
      "confirms the answering account.*A synth given no -c workspacesNative and no record for this prefix reads it " +
      'to tell a deployment born on workspaces from one that is not, so it stops here'));
    await expect(resolveWorkspacesNative(DETECTING, readers({ kind: 'value', value: 'yes', account: 'deployment' })))
      .rejects.toThrow('Invalid SSM parameter /voc/projects/workspaces-native: "yes".');
    expect(fake.asked.stacks).toStrictEqual([]);
  });

  it('never turns the switch on from a record nothing confirms as the deployment\'s', async () => {
    await expect(resolveWorkspacesNative(DETECTING, readers({ kind: 'value', value: 'true', account: 'unreadable' })))
      .rejects.toThrow("nothing confirms the answering account as the deployment's, so the synth stops here");
  });

  it('reads nothing outside the CDK CLI and builds the switch off', async () => {
    const fake = readers(RECORD_ON);
    await expect(resolveWorkspacesNative({ ...DETECTING, viaCli: false }, fake)).resolves.toStrictEqual({ on: false });
    expect(fake.asked).toStrictEqual({ records: [], stacks: [] });
  });

  it('builds it off for a CLI run with no account, and says it was not detected', async () => {
    const fake = readers(NO_RECORD);
    const resolved = await resolveWorkspacesNative({ ...DETECTING, account: undefined }, fake);
    expect(resolved).toStrictEqual({ on: false, note: 'workspacesNative is off for this synth of the deployment ' +
      'without a prefix: it was not detected, the CDK CLI having found no account (no credentials). Give -c ' +
      'workspacesNative=true|false, or synthesize with credentials.' });
    expect(fake.asked).toStrictEqual({ records: [], stacks: [] });
  });
});

describe('a switch given', () => {
  it('refuses -c workspacesNative=false over a record that says true, as before', async () => {
    const off: SwitchResolution = { ...DETECTING, ask: { on: false, explicit: true, unrecorded: false } };
    await expect(resolveWorkspacesNative(off, readers(RECORD_ON))).rejects.toThrow(new RegExp(
      "^SSM parameter /voc/projects/workspaces-native records the projects' switch on for the deployment without a " +
      'prefix.*but this synth has it off'));
  });

  it('keeps an existing deployment given -c workspacesNative=true on, reading nothing', async () => {
    const fake = readers(NO_RECORD, EXISTING);
    const on: SwitchResolution = { ...DETECTING, ask: { on: true, explicit: true, unrecorded: true } };
    await expect(resolveWorkspacesNative(on, fake)).resolves.toStrictEqual({ on: true, note: undefined });
    expect(fake.asked).toStrictEqual({ records: [], stacks: [] });
  });

  it('keeps an existing deployment given false off, with the record absent and no stack read', async () => {
    const fake = readers(NO_RECORD, EXISTING);
    const off: SwitchResolution = { ...DETECTING, ask: { on: false, explicit: true, unrecorded: false } };
    await expect(resolveWorkspacesNative(off, fake)).resolves.toStrictEqual({ on: false, note: undefined });
    expect(fake.asked.stacks).toStrictEqual([]);
  });
});

describe("VocCoreStack's status", () => {
  it.each(['REVIEW_IN_PROGRESS', 'DELETE_COMPLETE', 'ROLLBACK_COMPLETE'])('counts %s as not there', (status) => {
    expect(coreStackExists({ kind: 'found', status, account: 'deployment' }, undefined, 'VocCoreStack')).toBe(false);
  });

  it.each(['CREATE_COMPLETE', 'UPDATE_COMPLETE', 'UPDATE_ROLLBACK_COMPLETE', 'UPDATE_IN_PROGRESS',
    'DELETE_IN_PROGRESS', 'DELETE_FAILED', 'IMPORT_COMPLETE'])('counts %s as an existing deployment', (status) => {
    expect(coreStackExists({ kind: 'found', status, account: 'deployment' }, undefined, 'VocCoreStack')).toBe(true);
  });

  it.each(['CREATE_IN_PROGRESS', 'ROLLBACK_IN_PROGRESS', 'ROLLBACK_FAILED'])(
    'stops the synth while the first create is %s', (status) => {
      expect(() => coreStackExists({ kind: 'found', status, account: 'deployment' }, undefined, 'VocCoreStack'))
        .toThrow(`found it ${status}, its first create not settled`);
    });

  it('counts no stack of the name as not there', () => {
    expect(coreStackExists({ kind: 'not-found' }, undefined, 'VocCoreStack')).toBe(false);
  });
});
