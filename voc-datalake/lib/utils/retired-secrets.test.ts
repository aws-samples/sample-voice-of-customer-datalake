/**
 * lib/utils/retired-secrets.ts (the PR #606 review, tenet 7): the two secrets 8.00.00 retires are built only for an
 * existing deployment's upgrade, never for a new one, told apart by the deployed record and VocCoreStack's existence
 * as voc-projects' TTL is (deployed-flag-detect.ts), with fake readers (no test calls AWS); a value given decides
 * alone; and VocCoreStack builds them, their exports and their copy only when kept.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it, vi } from 'vitest';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import type { DeployedFlagResolution } from './deployed-flag-detect';
import { parseRetiredSecrets, resolveRetiredSecrets, retiredSecretsParameterName } from './retired-secrets';
import type { StackRead, SwitchReaders } from './workspaces-native-detect';
import type { DeployedRead } from './workspaces-native';

const ACCOUNT = '222222222222';
/** bin/'s situation with no value given, run by the CDK CLI with an account. */
const DETECTING: DeployedFlagResolution = {
  given: undefined, prefix: undefined, account: ACCOUNT, region: 'us-east-1', bootstrapQualifier: undefined,
  viaCli: true,
};
const NO_RECORD: DeployedRead = { kind: 'not-found', account: 'deployment' };
const NEW: StackRead = { kind: 'not-found' };
const EXISTING: StackRead = { kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' };

function fakeReaders(record: DeployedRead, stack: StackRead = NEW) {
  return { record: vi.fn<SwitchReaders['record']>().mockResolvedValue(record),
    stack: vi.fn<SwitchReaders['stack']>().mockResolvedValue(stack) };
}

describe('the retired secrets detected when none is given', () => {
  it('are not built for a new deployment: no record, and VocCoreStack not there', async () => {
    const fake = fakeReaders(NO_RECORD);
    await expect(resolveRetiredSecrets(DETECTING, fake)).resolves.toStrictEqual({ on: false });
    expect(fake.record.mock.calls[0]?.[0].parameterName).toBe('/voc/upgrade/retired-secrets');
    expect(fake.stack.mock.calls).toStrictEqual([[{ stackName: 'VocCoreStack', region: 'us-east-1', account: ACCOUNT }]]);
  });

  it('are built for an existing deployment with no record (its first 8.00.00 deploy, the upgrade)', async () => {
    await expect(resolveRetiredSecrets(DETECTING, fakeReaders(NO_RECORD, EXISTING))).resolves.toStrictEqual({ on: true });
  });

  it.each([['true', true], ['false', false]])('keep what the record says (%s), never reading the stack', async (value, on) => {
    const fake = fakeReaders({ kind: 'value', value, account: 'deployment' }, EXISTING);
    await expect(resolveRetiredSecrets(DETECTING, fake)).resolves.toStrictEqual({ on });
    expect(fake.stack).not.toHaveBeenCalled();
  });

  it("read a prefixed deployment's own record and stack", async () => {
    const fake = fakeReaders(NO_RECORD, EXISTING);
    await resolveRetiredSecrets({ ...DETECTING, prefix: 'b' }, fake);
    expect(fake.record.mock.calls[0]?.[0].parameterName).toBe('/b-voc/upgrade/retired-secrets');
    expect(fake.stack.mock.calls[0]?.[0].stackName).toBe('b-VocCoreStack');
  });

  it('stop on a record that holds anything but "true" or "false", and on an untrusted read', async () => {
    await expect(resolveRetiredSecrets(DETECTING, fakeReaders({ kind: 'value', value: 'yes', account: 'deployment' })))
      .rejects.toThrow('Invalid SSM parameter /voc/upgrade/retired-secrets: "yes".');
    await expect(resolveRetiredSecrets(DETECTING, fakeReaders({ kind: 'not-found', account: 'other' })))
      .rejects.toThrow('The read of SSM parameter /voc/upgrade/retired-secrets');
  });
});

describe('what decides without a read', () => {
  it.each([true, false])('an explicit -c keepRetiredSecrets=%s decides alone', async (given) => {
    const fake = fakeReaders(NO_RECORD, EXISTING);
    await expect(resolveRetiredSecrets({ ...DETECTING, given }, fake)).resolves.toStrictEqual({ on: given });
    expect(fake.record).not.toHaveBeenCalled();
    expect(fake.stack).not.toHaveBeenCalled();
  });

  it('a run the CDK CLI does not run builds them (the upgrade shape the tests and the audit read)', async () => {
    await expect(resolveRetiredSecrets({ ...DETECTING, viaCli: false }, fakeReaders(NO_RECORD))).resolves
      .toStrictEqual({ on: true });
  });

  it('a CLI run with no account does not, and says so', async () => {
    const resolved = await resolveRetiredSecrets({ ...DETECTING, account: undefined }, fakeReaders(NO_RECORD));
    expect(resolved.on).toBe(false);
    expect(resolved.note).toContain('keepRetiredSecrets is off for this synth');
  });

  it('reads the flag strictly and names the record per prefix', () => {
    expect([parseRetiredSecrets(undefined), parseRetiredSecrets('true'), parseRetiredSecrets(false)])
      .toStrictEqual([undefined, true, false]);
    expect(() => parseRetiredSecrets('yes')).toThrow('Invalid -c keepRetiredSecrets="yes"');
    expect(retiredSecretsParameterName('b')).toBe('/b-voc/upgrade/retired-secrets');
  });
});

describe('VocCoreStack', () => {
  const secrets = (template: Template): string[] => Object.keys(template.findResources('AWS::SecretsManager::Secret'))
    .filter((id) => /^(CdnSigningKeySecret|DesignIntegrationsSecret)/.test(id));

  it('builds neither retired secret, export nor copy for a new deployment (-c keepRetiredSecrets=false)', () => {
    const fresh = synthCoreTemplate({ protectData: 'false', keepRetiredSecrets: 'false' });
    expect(secrets(fresh)).toStrictEqual([]);
    expect(JSON.stringify(fresh.toJSON()['Outputs'] ?? {})).not.toMatch(/ExportsOutputRef(CdnSigningKeySecret|DesignIntegrationsSecret)/);
    expect(JSON.stringify(fresh.findResources('Custom::CdnSigningKeys'))).not.toMatch(/Legacy/);
  }, SYNTH_TIMEOUT_MS);

  it('builds both for an existing deployment (-c keepRetiredSecrets=true), as a stack built without bin/ does', () => {
    expect(secrets(synthCoreTemplate({ protectData: 'false', keepRetiredSecrets: 'true' }))).toHaveLength(2);
    expect(secrets(synthCoreTemplate({ protectData: 'false' }))).toHaveLength(2);
  }, SYNTH_TIMEOUT_MS);
});
