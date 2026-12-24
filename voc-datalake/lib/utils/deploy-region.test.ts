/**
 * lib/utils/deploy-region.ts (8.00.00): a new deployment goes to us-east-1, an existing one stays where it is, and a
 * `-c region` must be the credentials' region, with fake stack readers (no test calls AWS); then twice through bin/ as
 * the CDK CLI runs it (synth-app.ts `deployedRead`), each a refusal before any stack is built. The stack statuses'
 * reading: workspaces-native-detect.test.ts.
 */
import { afterAll, describe, expect, it } from 'vitest';

import { appRegion, checkDeployRegion, parseRegionFlag, type RegionCheck } from './deploy-region';
import { onceStackReader, type StackRead, type StackReader, type StackRequest } from './workspaces-native-detect';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead } from '../test-support/synth-app';

const ACCOUNT = '111111111111';
/** bin/'s situation with no -c region, run by the CDK CLI with an account, credentials in us-east-1. */
const CLI: RegionCheck = { given: undefined, region: 'us-east-1', prefix: undefined, account: ACCOUNT, viaCli: true };
const EXISTING: StackRead = { kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' };
const NEW_DEPLOYMENT_WORDS = 'A new deployment goes to us-east-1, the recommended region (every feature runs there: ' +
  'see docs/deployment.md, "Region" (#region)). Run with AWS_REGION=us-east-1, or deploy here with -c ' +
  'region=eu-west-1.';

/** A reader answering `answer`, keeping what it was asked. */
function reader(answer: StackRead = { kind: 'not-found' }): StackReader & { asked: StackRequest[] } {
  const asked: StackRequest[] = [];
  return Object.assign((request: StackRequest) => {
    asked.push(request);
    return Promise.resolve(answer);
  }, { asked });
}

describe('a new deployment (no -c region, no VocCoreStack)', () => {
  it('goes on in us-east-1, reading VocCoreStack there', async () => {
    const read = reader();
    await expect(checkDeployRegion(CLI, read)).resolves.toBeUndefined();
    expect(read.asked).toStrictEqual([{ stackName: 'VocCoreStack', region: 'us-east-1', account: ACCOUNT }]);
  });

  it('stops in any other region, naming AWS_REGION=us-east-1 and the flag for that region', async () => {
    await expect(checkDeployRegion({ ...CLI, region: 'eu-west-1' }, reader())).rejects.toThrow(NEW_DEPLOYMENT_WORDS);
  });

  it('counts a stack that holds nothing (a failed first create) as new', async () => {
    const rolledBack: StackRead = { kind: 'found', status: 'ROLLBACK_COMPLETE', account: 'deployment' };
    await expect(checkDeployRegion({ ...CLI, region: 'eu-west-1' }, reader(rolledBack)))
      .rejects.toThrow('A new deployment goes to us-east-1');
  });
});

describe('an existing deployment (no -c region)', () => {
  it('stays in its region with no flag and nothing said', async () => {
    await expect(checkDeployRegion({ ...CLI, region: 'us-west-2' }, reader(EXISTING))).resolves.toBeUndefined();
  });

  it("reads a prefixed deployment's own VocCoreStack", async () => {
    const read = reader(EXISTING);
    await expect(checkDeployRegion({ ...CLI, region: 'us-west-2', prefix: 'b' }, read)).resolves.toBeUndefined();
    expect(read.asked).toStrictEqual([{ stackName: 'b-VocCoreStack', region: 'us-west-2', account: ACCOUNT }]);
  });

  it("stops when only the unprefixed deployment's stack is there, a prefixed one being new", async () => {
    const read: StackReader = (request) => Promise.resolve(request.stackName === 'VocCoreStack'
      ? EXISTING : { kind: 'not-found' });
    await expect(checkDeployRegion({ ...CLI, region: 'us-west-2', prefix: 'b' }, read))
      .rejects.toThrow('deploy here with -c region=us-west-2');
  });
});

describe('a stack read that cannot be trusted', () => {
  it('stops the synth when DescribeStacks fails, never guessing a new or an existing deployment', async () => {
    const failed: StackRead = { kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' };
    await expect(checkDeployRegion({ ...CLI, region: 'us-west-2' }, reader(failed))).rejects.toThrow(
      'The read of CloudFormation stack VocCoreStack, which tells a new deployment from an existing one for the ' +
      'deployment without a prefix, failed: ThrottlingException: slow. A synth given no -c region reads it to ' +
      "decide the deployment's region (an existing deployment stays where it is, a new one goes to us-east-1), so " +
      'it stops here: retry once the error has passed');
  });

  it('stops the synth on no credentials, a denial, another account or a first create not settled', async () => {
    const answers: StackRead[] = [
      { kind: 'no-credentials' },
      { kind: 'failed', error: 'AccessDenied: no', cause: 'denied' },
      { kind: 'found', status: 'UPDATE_COMPLETE', account: 'other' },
      { kind: 'found', status: 'CREATE_IN_PROGRESS', account: 'deployment' },
    ];
    const outcomes = await Promise.allSettled(answers.map((answer) => checkDeployRegion(CLI, reader(answer))));
    expect(outcomes.map((outcome) => outcome.status)).toStrictEqual(['rejected', 'rejected', 'rejected', 'rejected']);
  });
});

describe('-c region given', () => {
  it("goes on when it is the credentials' region, reading nothing, a new deployment outside us-east-1 included",
    async () => {
      const read = reader();
      await expect(checkDeployRegion({ ...CLI, region: 'eu-west-1', given: 'eu-west-1' }, read))
        .resolves.toBeUndefined();
      expect(read.asked).toStrictEqual([]);
    });

  it("stops when it names another region than the credentials', saying to run with AWS_REGION", async () => {
    await expect(checkDeployRegion({ ...CLI, region: 'us-west-2', given: 'eu-west-1' }, reader(EXISTING)))
      .rejects.toThrow("-c region=eu-west-1 names another region than the credentials' (us-west-2). Every repo " +
        "script (the API stage refresh, the frontend deploy, update-env.sh, test-api.sh) reads the stacks in the " +
        "credentials' region, so the two must be one: run with AWS_REGION=eu-west-1");
  });

  it.each([['', '""'], ['US-EAST-1', '"US-EAST-1"'], ['us-east-1 ', '"us-east-1 "'], ['useast1', '"useast1"'],
    [true, 'true'], [1, '1'], [null, 'null']])('stops the synth on the malformed value %j', async (given, shown) => {
    const read = reader(EXISTING);
    await expect(checkDeployRegion({ ...CLI, given }, read)).rejects.toThrow(`Invalid -c region: ${shown}. Give an ` +
      'AWS region name such as us-east-1');
    expect(read.asked).toStrictEqual([]);
  });

  it.each(['us-east-1', 'ap-southeast-2', 'eu-central-2', 'us-gov-west-1', 'cn-north-1', 'us-isob-east-1'])(
    'takes the region name %s', (name) => {
      expect(parseRegionFlag(name)).toBe(name);
    });

  it('takes no flag as none', () => {
    expect(parseRegionFlag(undefined)).toBeUndefined();
  });
});

describe('a run the rule does not check', () => {
  it('reads and checks nothing outside the CDK CLI, a new deployment and a flag included', async () => {
    const read = reader();
    const outside: RegionCheck = { ...CLI, viaCli: false, region: 'eu-west-1', given: 'not a region' };
    await expect(checkDeployRegion(outside, read)).resolves.toBeUndefined();
    expect(read.asked).toStrictEqual([]);
  });

  it('reads and checks nothing for a CLI run with no account (no credentials)', async () => {
    const read = reader();
    await expect(checkDeployRegion({ ...CLI, account: undefined, region: 'eu-west-1' }, read)).resolves
      .toBeUndefined();
    expect(read.asked).toStrictEqual([]);
  });

  it("builds the app in the credentials' region, else us-east-1, as before", () => {
    expect([appRegion('us-west-2'), appRegion(undefined), appRegion('')])
      .toStrictEqual(['us-west-2', 'us-east-1', 'us-east-1']);
  });
});

describe('the one stack read', () => {
  it("asks DescribeStacks once for the region check and the switch's detection of the same stack", async () => {
    const read = reader(EXISTING);
    const once = onceStackReader(read);
    const request = { stackName: 'VocCoreStack', region: 'us-west-2', account: ACCOUNT };
    const answers = await Promise.all([once(request), once({ ...request })]);
    expect(answers).toStrictEqual([EXISTING, EXISTING]);
    expect(read.asked).toStrictEqual([request]);
  });

  it('reads another stack, region or account on its own', async () => {
    const read = reader(EXISTING);
    const once = onceStackReader(read);
    const request = { stackName: 'VocCoreStack', region: 'us-west-2', account: ACCOUNT };
    await Promise.all([once(request), once({ ...request, stackName: 'b-VocCoreStack' }),
      once({ ...request, region: 'us-east-1' }), once({ ...request, account: '222222222222' })]);
    expect(read.asked).toHaveLength(4);
  });
});

// ── Through bin/ as the CDK CLI runs it (a fake read): each stops before any stack is built ────────────────────────
afterAll(cleanupAssemblyDirs);

describe('the rule through bin/', () => {
  const noRecord: FakeDeployedRead = { parameterName: '/voc/projects/workspaces-native',
    answer: { kind: 'not-found', account: 'deployment' } };

  it('stops a new deployment outside us-east-1, with no assembly to deploy', () => {
    expect(() => synthApp({}, 'eu-west-1', { deployedRead: { ...noRecord, stack: { kind: 'not-found' } } }))
      .toThrow(NEW_DEPLOYMENT_WORDS);
  }, SYNTH_TIMEOUT_MS);

  it("stops a -c region that is not the credentials' region", () => {
    expect(() => synthApp({ region: 'eu-west-1' }, 'us-east-1', { deployedRead: noRecord }))
      .toThrow("-c region=eu-west-1 names another region than the credentials' (us-east-1)");
  }, SYNTH_TIMEOUT_MS);
});
