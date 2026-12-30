/**
 * lib/utils/projects-ttl-detect.ts and projects-ttl.ts (8.00.00, G123): voc-projects' TTL on for a new deployment and
 * off for an existing one, told apart by the deployed record and VocCoreStack's existence, with fake readers (no test
 * calls AWS); a value given decides alone. Through bin/: app-projects-ttl.test.ts.
 */
import { describe, expect, it, vi } from 'vitest';

import { parseProjectsTtl, projectsTtlParameterName } from './projects-ttl';
import { resolveProjectsTtl, type ProjectsTtlResolution } from './projects-ttl-detect';
import type { StackRead, SwitchReaders } from './workspaces-native-detect';
import type { DeployedRead } from './workspaces-native';

const ACCOUNT = '222222222222';
/** bin/'s situation with no value given, run by the CDK CLI with an account. */
const DETECTING: ProjectsTtlResolution = {
  given: undefined, prefix: undefined, account: ACCOUNT, region: 'us-east-1', bootstrapQualifier: undefined,
  viaCli: true,
};
const NO_RECORD: DeployedRead = { kind: 'not-found', account: 'deployment' };
const NEW: StackRead = { kind: 'not-found' };
const EXISTING: StackRead = { kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' };

/** Fake readers answering the record read with `record` and the stack read with `stack`. */
function fakeReaders(record: DeployedRead, stack: StackRead = NEW) {
  return { record: vi.fn<SwitchReaders['record']>().mockResolvedValue(record),
    stack: vi.fn<SwitchReaders['stack']>().mockResolvedValue(stack) };
}

describe("voc-projects' TTL detected when none is given", () => {
  it('turns it on for a new deployment: no record, and VocCoreStack not there', async () => {
    const fake = fakeReaders(NO_RECORD);
    await expect(resolveProjectsTtl(DETECTING, fake)).resolves.toStrictEqual({ on: true });
    expect(fake.record.mock.calls).toStrictEqual([[{ parameterName: '/voc/projects/ttl', region: 'us-east-1',
      account: ACCOUNT, bootstrapParameterName: '/cdk-bootstrap/hnb659fds/version' }]]);
    expect(fake.stack.mock.calls).toStrictEqual([[{ stackName: 'VocCoreStack', region: 'us-east-1', account: ACCOUNT }]]);
  });

  it('keeps an existing deployment with no record off, its info line naming the scan and the flag', async () => {
    await expect(resolveProjectsTtl(DETECTING, fakeReaders(NO_RECORD, EXISTING))).resolves.toStrictEqual({
      on: false, notice: 'enableProjectsTtl is off for the deployment without a prefix: VocCoreStack already exists ' +
        'in this account and region and SSM parameter /voc/projects/ttl is absent, so voc-projects expires nothing, ' +
        'as before 8.00.00. To turn it on, run scripts/projects/scan_projects_ttl.py on the table, then deploy once ' +
        'with -c enableProjectsTtl=true (later deploys keep it): docs/deployment.md#projects-ttl.' });
  });

  it.each([['true', true], ['false', false]])('keeps what the record says (%s), never reading the stack', async (value, on) => {
    const fake = fakeReaders({ kind: 'value', value, account: 'deployment' }, EXISTING);
    await expect(resolveProjectsTtl(DETECTING, fake)).resolves.toStrictEqual({ on });
    expect(fake.stack).not.toHaveBeenCalled();
  });

  it("reads a prefixed deployment's own record and stack", async () => {
    const fake = fakeReaders(NO_RECORD, EXISTING);
    await resolveProjectsTtl({ ...DETECTING, prefix: 'b' }, fake);
    expect(fake.record.mock.calls[0]?.[0].parameterName).toBe('/b-voc/projects/ttl');
    expect(fake.stack.mock.calls[0]?.[0].stackName).toBe('b-VocCoreStack');
  });

  it('stops on a record that holds anything but "true" or "false"', async () => {
    await expect(resolveProjectsTtl(DETECTING, fakeReaders({ kind: 'value', value: 'yes', account: 'deployment' })))
      .rejects.toThrow('Invalid SSM parameter /voc/projects/ttl: "yes".');
  });

  it.each<[string, DeployedRead]>([
    ['a failed read', { kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' }],
    ['no usable credentials', { kind: 'no-credentials' }],
    ["another account's answer", { kind: 'not-found', account: 'other' }],
    ['a not found nothing confirms', { kind: 'not-found', account: 'unbootstrapped' }],
  ])('stops on %s of the record, never guessing new', async (_label, read) => {
    const fake = fakeReaders(read);
    await expect(resolveProjectsTtl(DETECTING, fake))
      .rejects.toThrow("The read of SSM parameter /voc/projects/ttl, voc-projects' TTL as deployed for the deployment " +
        'without a prefix');
    expect(fake.stack).not.toHaveBeenCalled();
  });

  it('stops on a VocCoreStack read that cannot be trusted', async () => {
    await expect(resolveProjectsTtl(DETECTING, fakeReaders(NO_RECORD, { kind: 'found', status: 'UPDATE_COMPLETE',
      account: 'other' }))).rejects.toThrow("no -c enableProjectsTtl and no deployed record of it reads it to decide " +
      "voc-projects' TTL");
  });
});

describe('what decides without a read', () => {
  it.each([true, false])('a value given (%s) decides alone', async (given) => {
    const fake = fakeReaders(NO_RECORD);
    await expect(resolveProjectsTtl({ ...DETECTING, given }, fake)).resolves.toStrictEqual({ on: given });
    expect(fake.record).not.toHaveBeenCalled();
    expect(fake.stack).not.toHaveBeenCalled();
  });

  it('a run the CDK CLI does not run builds it off and reads nothing', async () => {
    const fake = fakeReaders(NO_RECORD);
    await expect(resolveProjectsTtl({ ...DETECTING, viaCli: false }, fake)).resolves.toStrictEqual({ on: false });
    expect(fake.record).not.toHaveBeenCalled();
  });

  it('a CLI run with no account builds it off and says so', async () => {
    const resolved = await resolveProjectsTtl({ ...DETECTING, account: undefined }, fakeReaders(NO_RECORD));
    expect(resolved.on).toBe(false);
    expect(resolved.note).toContain('it was not detected, the CDK CLI having found no account');
  });
});

describe('the flag and its record', () => {
  it.each<[unknown, boolean | undefined]>([[undefined, undefined], [null, undefined], ['', undefined], [true, true],
    ['true', true], [false, false], ['false', false]])('reads %j as %j', (raw, expected) => {
    expect(parseProjectsTtl(raw)).toBe(expected);
  });

  it('refuses any other value, so a typo never deploys the opposite', () => {
    expect(() => parseProjectsTtl('yes')).toThrow('Invalid -c enableProjectsTtl="yes": expected true or false.');
  });

  it('names the record per deployment prefix', () => {
    expect([projectsTtlParameterName(undefined), projectsTtlParameterName('b')])
      .toStrictEqual(['/voc/projects/ttl', '/b-voc/projects/ttl']);
  });
});
