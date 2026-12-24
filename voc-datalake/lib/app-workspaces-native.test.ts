/**
 * `-c workspacesNative=true` across the WHOLE app (3h-S12a-1, lib/utils/workspaces-native.ts): every Lambda of every
 * stack, Python and Node, inline or bundled, gets `PROJECTS_RESOLVE=true`, and VocCoreStack writes the switch's
 * deployed record, the SSM parameter a later synth reads back. Those reads, and 8.00.00's detection of a switch not
 * given (VocCoreStack's existence, lib/utils/workspaces-native-detect.ts), go through bin/ as the CDK CLI runs it,
 * answered by a fake (synth-app.ts `deployedRead`): no test calls AWS. The default synth (outside the CLI, so nothing
 * read and the switch built off) is pinned byte-for-byte by app-baseline.test.ts.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import {
  cleanupAssemblyDirs, diagnostics, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead, type SynthResult,
} from './test-support/synth-app';
import { PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON } from './utils/workspaces-native';

const ResourcesSchema = z.object({ Resources: z.record(z.string(), z.object({
  Type: z.string(),
  Properties: z.object({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional() })
    .optional(),
})) });
const ParametersSchema = z.object({ Resources: z.record(z.string(), z.object({
  Type: z.string(),
  Properties: z.record(z.string(), z.unknown()).optional(),
  DeletionPolicy: z.string().optional(),
})) });

/** CDK's own handlers, raw `CfnResource`s of the function type the aspect does not visit, which run none of this
 *  repo's code (log-retention.ts names the same kinds): the S3 auto-delete and bucket notifications handlers, and a
 *  cross-region export's reader and writer. */
const CDK_HANDLERS = /^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)/;
/** The unprefixed deployment's record and its one value, written out rather than imported: the oracle. */
const PARAMETER = '/voc/projects/workspaces-native';
const DEPLOYED_ON = 'true';
/** The read's answer `answer` for the unprefixed deployment's parameter (or `parameterName`'s). */
const reading = (answer: FakeDeployedRead['answer'], parameterName = PARAMETER): FakeDeployedRead =>
  ({ parameterName, answer });
/** The read's answer when the parameter holds `value` in the deployment's own account. */
const holding = (value: string, parameterName = PARAMETER): FakeDeployedRead =>
  reading({ kind: 'value', value, account: 'deployment' }, parameterName);

// With the switch on nothing is read: a read that would fail does not stop this synth.
const native = synthApp({ workspacesNative: 'true' }, undefined,
  { deployedRead: reading({ kind: 'failed', error: 'AccessDeniedException: denied', cause: 'denied' }) });
afterAll(cleanupAssemblyDirs);

describe('workspacesNative=true', () => {
  it('sets PROJECTS_RESOLVE=true on every Lambda of every stack', () => {
    const functions = native.stackNames.flatMap((stack) => Object.entries(ResourcesSchema.parse(native.template(stack))
      .Resources).filter(([id, resource]) => resource.Type === 'AWS::Lambda::Function' && !CDK_HANDLERS.test(id))
      .map(([id, resource]) => ({ id: `${stack}/${id}`, value: resource.Properties?.Environment?.Variables[PROJECTS_RESOLVE_ENV] })));
    expect(functions.length).toBeGreaterThan(20);
    expect(functions.filter((fn) => fn.value !== PROJECTS_RESOLVE_ON).map((fn) => fn.id)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are', () => {
    const records = native.stackNames.flatMap((stack) => Object.values(ParametersSchema.parse(native.template(stack))
      .Resources).filter((resource) => resource.Type === 'AWS::SSM::Parameter')
      .map(({ Properties: p, DeletionPolicy }) => ({ stack, name: p?.Name, value: p?.Value, DeletionPolicy }))
      .filter((record) => record.name === PARAMETER));
    expect(records).toStrictEqual([
      { stack: 'VocCoreStack', name: PARAMETER, value: DEPLOYED_ON, DeletionPolicy: 'RetainExceptOnCreate' }]);
  }, SYNTH_TIMEOUT_MS);
});

describe('the deployed record read back by bin/ as the CDK CLI runs it (a fake read)', () => {
  it('fails the synth of -c workspacesNative=false whose read finds the switch deployed on', () => {
    expect(() => synthApp({ workspacesNative: 'false' }, undefined, { deployedRead: holding(DEPLOYED_ON) }))
      .toThrow(new RegExp(`SSM parameter ${PARAMETER} records the projects' switch on for the deployment without a ` +
        'prefix'));
  }, SYNTH_TIMEOUT_MS);

  it("fails a prefixed deployment's -c workspacesNative=false whose own parameter says on", () => {
    const deployedRead = holding(DEPLOYED_ON, '/b-voc/projects/workspaces-native');
    expect(() => synthApp({ deploymentPrefix: 'b', workspacesNative: 'false' }, undefined, { deployedRead }))
      .toThrow(/SSM parameter \/b-voc\/projects\/workspaces-native records the projects' switch on for the deployment/);
  }, SYNTH_TIMEOUT_MS);

  it('fails the synth when the parameter holds anything but "true", naming it', () => {
    expect(() => synthApp({}, undefined, { deployedRead: holding('yes') }))
      .toThrow(`Invalid SSM parameter ${PARAMETER}: "yes".`);
  }, SYNTH_TIMEOUT_MS);

  it('fails the synth closed when the read fails, naming ssm:GetParameter', () => {
    const deployedRead = reading({ kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' });
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(new RegExp(`The read of SSM parameter ` +
      `${PARAMETER}.*failed: ThrottlingException: slow\\..*stops here: retry once the error has passed.*` +
      'ssm:GetParameter on it'));
  }, SYNTH_TIMEOUT_MS);

  it("fails the synth when another account than the deployment's answers not found", () => {
    const deployedRead = reading({ kind: 'not-found', account: 'other' });
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(new RegExp(`The read of SSM parameter ` +
      `${PARAMETER}.*was answered by another account than the deployment's.*set AWS_PROFILE`));
  }, SYNTH_TIMEOUT_MS);

  it("fails the synth when nothing confirms the answering account as the deployment's", () => {
    const deployedRead = reading({ kind: 'not-found', account: 'unbootstrapped' });
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(new RegExp(`The read of SSM parameter ` +
      `${PARAMETER}.*found nothing, and nothing confirms the answering account.*bootstrap with npm run ` +
      'cdk:bootstrap.*set AWS_PROFILE'));
  }, SYNTH_TIMEOUT_MS);

  it('fails the synth closed when the app finds no usable credentials while the CLI has the account', () => {
    const deployedRead = reading({ kind: 'no-credentials' });
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(new RegExp(`The read of SSM parameter ` +
      `${PARAMETER}.*could not run: the app's own AWS SDK found no usable credentials.*set AWS_PROFILE`));
  }, SYNTH_TIMEOUT_MS);

  it("goes ahead on the deployment's own not found, an existing VocCoreStack keeping the switch off", () => {
    const deployedRead = reading({ kind: 'not-found', account: 'deployment' });
    expect(resolvingLambdas(synthApp({}, undefined, { deployedRead }))).toStrictEqual({ resolving: 0 });
  }, SYNTH_TIMEOUT_MS);
});

/** How many of the repo's Lambdas carry `PROJECTS_RESOLVE` in `synthed`, beside how many there are (> 20). */
function lambdasOf(synthed: SynthResult): { resolving: number; lambdas: number } {
  const lambdas = synthed.stackNames.flatMap((stack) => Object.entries(ResourcesSchema.parse(synthed.template(stack))
    .Resources).filter(([id, resource]) => resource.Type === 'AWS::Lambda::Function' && !CDK_HANDLERS.test(id)));
  return {
    resolving: lambdas.filter(([, resource]) => resource.Properties?.Environment?.Variables[PROJECTS_RESOLVE_ENV]
      === PROJECTS_RESOLVE_ON).length,
    lambdas: lambdas.length,
  };
}

/** `{resolving}`: none, or `'all'` when every one of more than 20 Lambdas resolves the projects. */
function resolvingLambdas(synthed: SynthResult): { resolving: number | 'all' } {
  const { resolving, lambdas } = lambdasOf(synthed);
  expect(lambdas).toBeGreaterThan(20);
  return { resolving: resolving === lambdas ? 'all' : resolving };
}

/** VocCoreStack's info lines that name the switch. */
const switchNotices = (synthed: SynthResult): string[] => synthed.annotations
  .filter(({ stack, type, data }) => stack === 'VocCoreStack' && type === 'aws:cdk:info'
    && data.startsWith('workspacesNative is off'))
  .map(({ data }) => data);

describe('the switch detected by bin/ when none is given (8.00.00, a fake read)', () => {
  it('turns it on for a new deployment: no record, no VocCoreStack; it writes the record that keeps it on', () => {
    const synthed = synthApp({}, undefined, { deployedRead: { ...reading({ kind: 'not-found', account: 'deployment' }),
      stack: { kind: 'not-found' } } });
    expect(resolvingLambdas(synthed)).toStrictEqual({ resolving: 'all' });
    expect(JSON.stringify(synthed.template('VocCoreStack'))).toContain(PARAMETER);
    expect(switchNotices(synthed)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('keeps an existing deployment with no record off, saying why in one info line', () => {
    const synthed = synthApp({}, undefined, { deployedRead: reading({ kind: 'not-found', account: 'deployment' }) });
    expect(resolvingLambdas(synthed)).toStrictEqual({ resolving: 0 });
    expect(switchNotices(synthed)).toStrictEqual([expect.stringContaining('VocCoreStack already exists in this ' +
      `account and region and SSM parameter ${PARAMETER} is absent`)]);
    expect(diagnostics(synthed).filter(({ data }) => data.includes('workspacesNative'))).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('keeps a deployment whose record says true on', () => {
    expect(resolvingLambdas(synthApp({}, undefined, { deployedRead: holding(DEPLOYED_ON) })))
      .toStrictEqual({ resolving: 'all' });
  }, SYNTH_TIMEOUT_MS);

  it('turns an existing deployment on with an explicit -c workspacesNative=true, the cut-over path', () => {
    const deployedRead = reading({ kind: 'not-found', account: 'deployment' });
    expect(resolvingLambdas(synthApp({ workspacesNative: 'true' }, undefined, { deployedRead })))
      .toStrictEqual({ resolving: 'all' });
  }, SYNTH_TIMEOUT_MS);

  it("detects a prefixed deployment's own stack", () => {
    const synthed = synthApp({ deploymentPrefix: 'b' }, undefined, { deployedRead: {
      ...reading({ kind: 'not-found', account: 'deployment' }, '/b-voc/projects/workspaces-native'),
      stack: { kind: 'not-found' } } });
    expect(resolvingLambdas(synthed)).toStrictEqual({ resolving: 'all' });
    expect(JSON.stringify(synthed.template('b-VocCoreStack'))).toContain('/b-voc/projects/workspaces-native');
  }, SYNTH_TIMEOUT_MS);

  it('stops the synth when DescribeStacks fails, with no assembly to deploy', () => {
    const deployedRead = { ...reading({ kind: 'not-found', account: 'deployment' }),
      stack: { kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' } } satisfies FakeDeployedRead;
    expect(() => synthApp({}, undefined, { deployedRead })).toThrow(new RegExp('The read of CloudFormation stack ' +
      'VocCoreStack, which tells a new deployment from an existing one.*failed: ThrottlingException: slow'));
  }, SYNTH_TIMEOUT_MS);

  it('reads nothing outside the CDK CLI and builds the switch off', () => {
    expect(resolvingLambdas(synthApp())).toStrictEqual({ resolving: 0 });
  }, SYNTH_TIMEOUT_MS);
});

// ── The switch recorded in cdk.context.json, with no -c ──────────────────────────────────────────────────────────
// VocCoreStack's creation seed of the platform's empty retention defaults (M0c, retention-defaults-seed.ts,
// `Custom::RetentionDefaultsBorn`) and every Lambda's `PROJECTS_RESOLVE` (app-aspects.ts) both come from bin/'s one
// `workspacesNativeSwitch` decision: a second read of the raw context (7.310.00's landing bug: it throws on the
// per-prefix record) or a stack deciding on its own would part them. With no -c the CDK CLI hands the file's record to
// the app as the context itself, which is how it is given here (synth-app.ts leaves the committed file's record out).

/** The app synthesized with the record `{"(no prefix)": on}` and no -c: VocCoreStack's seeds, and how many of the
 *  repo's Lambdas carry `PROJECTS_RESOLVE` against how many there are. */
function synthWithRecord(on: boolean): { seeds: number; resolving: number; lambdas: number } {
  const synthed = synthApp({ workspacesNative: { '(no prefix)': on } });
  const seeds = Object.values(ResourcesSchema.parse(synthed.template('VocCoreStack')).Resources)
    .filter((resource) => resource.Type === 'Custom::RetentionDefaultsBorn').length;
  return { seeds, ...lambdasOf(synthed) };
}

describe('the switch recorded in cdk.context.json, with no -c', () => {
  it('on: VocCoreStack seeds the retention defaults and every Lambda resolves the projects, from the one decision',
    () => {
      const { seeds, resolving, lambdas } = synthWithRecord(true);
      expect(lambdas).toBeGreaterThan(20);
      expect({ seeds, resolving }).toStrictEqual({ seeds: 1, resolving: lambdas });
    }, SYNTH_TIMEOUT_MS);

  it('off: no seed and no Lambda resolves the projects', () => {
    const { seeds, resolving, lambdas } = synthWithRecord(false);
    expect(lambdas).toBeGreaterThan(20);
    expect({ seeds, resolving }).toStrictEqual({ seeds: 0, resolving: 0 });
  }, SYNTH_TIMEOUT_MS);
});
