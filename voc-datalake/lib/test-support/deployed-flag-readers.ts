/**
 * What the specs of a flag detected per deployment share (lib/utils/deployed-flag-detect.ts: voc-projects' TTL,
 * projects-ttl-detect.ts, and the retired secrets, retired-secrets.ts): bin/'s situation with no value given, the
 * record's and VocCoreStack's answers, and fake readers of them (no test calls AWS).
 */
import { expect, vi } from 'vitest';

import type { DeployedFlagResolution, ResolvedDeployedFlag } from '../utils/deployed-flag-detect';
import type { DeployedRead } from '../utils/workspaces-native';
import type { StackRead, SwitchReaders } from '../utils/workspaces-native-detect';

export const ACCOUNT = '222222222222';
/** bin/'s situation with no value given, run by the CDK CLI with an account. */
export const DETECTING: DeployedFlagResolution = {
  given: undefined, prefix: undefined, account: ACCOUNT, region: 'us-east-1', bootstrapQualifier: undefined,
  viaCli: true,
};
export const NO_RECORD: DeployedRead = { kind: 'not-found', account: 'deployment' };
export const NEW: StackRead = { kind: 'not-found' };
export const EXISTING: StackRead = { kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' };

/** Fake readers answering the record read with `record` and the stack read with `stack`. */
export function fakeReaders(record: DeployedRead, stack: StackRead = NEW) {
  return { record: vi.fn<SwitchReaders['record']>().mockResolvedValue(record),
    stack: vi.fn<SwitchReaders['stack']>().mockResolvedValue(stack) };
}

/** A value `given` decides alone: `resolve` answers it with the deployment shaped by `stack`, reading nothing. */
export async function expectGivenDecidesAlone(
  resolve: (check: DeployedFlagResolution, readers: SwitchReaders) => Promise<ResolvedDeployedFlag>,
  given: boolean, stack: StackRead): Promise<void> {
  const fake = fakeReaders(NO_RECORD, stack);
  await expect(resolve({ ...DETECTING, given }, fake)).resolves.toStrictEqual({ on: given });
  expect(fake.record).not.toHaveBeenCalled();
  expect(fake.stack).not.toHaveBeenCalled();
}
