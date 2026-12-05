/**
 * lib/utils/workspaces-native.ts (3h-S12a-1): `-c workspacesNative` parsed strictly, and with it on every Lambda gets
 * `PROJECTS_RESOLVE=true`, the value lambda/shared/project_request_scope.py reads (LOCKSTEP). The whole app's synth:
 * app-workspaces-native.test.ts.
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { applyAppAspects } from './app-aspects';
import {
  DEPLOYED_ON, PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON, UNPREFIXED_KEY, bootstrapVersionParameterName,
  checkDeployedRecord, parseWorkspacesNative, recordedWorkspacesNative, unrecordedNote,
  workspacesNativeParameterName, workspacesNativeSwitch, writeDeployedRecord,
} from './workspaces-native';
import type {
  DeployedRead, DeployedRecordCheck, DeployedRecordReader, DeployedRecordRequest,
} from './workspaces-native';

const LAMBDA = join(__dirname, '..', '..', 'lambda');
/** A function's `PROJECTS_RESOLVE` alone, where it has an environment. */
const SwitchVariableSchema = z.record(z.string(), z.object({
  Properties: z.object({ Environment: z.object({ Variables: z.object({ [PROJECTS_RESOLVE_ENV]: z.unknown() }) }).optional() }),
}));

/** Each of two functions' `PROJECTS_RESOLVE` (a Python one and a Node one, in an app with `context`, rewritten by
 *  the app's aspects), or undefined where it has none. */
function variables(context: Record<string, unknown>): unknown[] {
  const app = new cdk.App({ context });
  const stack = new cdk.Stack(app, 'Fixture', { env: { account: '111111111111', region: 'us-east-1' } });
  new lambda.Function(stack, 'Py', {
    runtime: lambda.Runtime.PYTHON_3_15, handler: 'h.handler', code: lambda.Code.fromInline('def handler(e, c): pass'),
  });
  new lambda.Function(stack, 'Node', {
    runtime: lambda.Runtime.NODEJS_24_X, handler: 'index.handler', code: lambda.Code.fromInline('exports.handler = 1'),
  });
  applyAppAspects(app, { auditRowTables: {} });
  const functions = SwitchVariableSchema.parse(Template.fromStack(stack).findResources('AWS::Lambda::Function'));
  return Object.values(functions).map((fn) => fn.Properties.Environment?.Variables[PROJECTS_RESOLVE_ENV]);
}

describe('parseWorkspacesNative', () => {
  it.each([undefined, null, '', false, 'false'])('reads %s as off', (raw) => {
    expect(parseWorkspacesNative(raw)).toBe(false);
  });

  it.each([true, 'true'])('reads %s as on', (raw) => {
    expect(parseWorkspacesNative(raw)).toBe(true);
  });

  it.each(['True', 'yes', '1', 1, 'on'])('refuses %s, naming the flag', (raw) => {
    expect(() => parseWorkspacesNative(raw)).toThrow(/-c workspacesNative=/);
  });
});

describe('the projects switch on every Lambda', () => {
  it('sets PROJECTS_RESOLVE=true on every function, Python and Node, with -c workspacesNative=true', () => {
    expect(variables({ workspacesNative: 'true' })).toStrictEqual([PROJECTS_RESOLVE_ON, PROJECTS_RESOLVE_ON]);
  });

  it('sets nothing when off, so a default deployment does not move', () => {
    expect(variables({})).toStrictEqual([undefined, undefined]);
  });

  it('names the variable and its one value as the Python runtime reads them (LOCKSTEP)', () => {
    const python = readFileSync(join(LAMBDA, 'shared', 'project_request_scope.py'), 'utf8');
    expect(python).toMatch(new RegExp(`^RESOLVE_ENV: Final = '${PROJECTS_RESOLVE_ENV}'$`, 'm'));
    expect(python).toMatch(new RegExp(`^RESOLVE_ON: Final = '${PROJECTS_RESOLVE_ON}'$`, 'm'));
  });
});

describe('the switch recorded per deployment prefix (3h-S12a-2a)', () => {
  const RECORD = { b: true };

  it('refuses a -c that turns off the true cdk.context.json records for this prefix, naming the key to edit', () => {
    expect(() => workspacesNativeSwitch('false', RECORD, 'b'))
      .toThrow(/records "workspacesNative": \{"b": true\} for the deployment with prefix b\. To change it, edit/);
  });

  it('refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding', () => {
    expect(() => workspacesNativeSwitch('true', { b: false }, 'b'))
      .toThrow(/^-c workspacesNative=true contradicts .*\{"b": false\}.*and deploy without the -c\.$/);
  });

  it("never turns on, nor holds on, a deployment another prefix's record names", () => {
    expect(workspacesNativeSwitch(RECORD, RECORD, undefined)).toStrictEqual({ on: false, unrecorded: false });
    expect(workspacesNativeSwitch('false', RECORD, undefined)).toStrictEqual({ on: false, unrecorded: false });
  });

  it('keeps the recorded true on for its prefix on a deploy that gives no -c, with nothing to say', () => {
    expect(workspacesNativeSwitch(RECORD, RECORD, 'b')).toStrictEqual({ on: true, unrecorded: false });
    expect(workspacesNativeSwitch({ [UNPREFIXED_KEY]: true }, undefined, undefined))
      .toStrictEqual({ on: true, unrecorded: false });
  });

  it('says for this prefix when the switch is on from -c alone', () => {
    expect(workspacesNativeSwitch('true', RECORD, undefined)).toStrictEqual({ on: true, unrecorded: true });
    expect(unrecordedNote(undefined)).toContain(`for the deployment without a prefix: record "workspacesNative": ` +
      `{"${UNPREFIXED_KEY}": true} in voc-datalake/cdk.context.json for this prefix`);
    expect(unrecordedNote(undefined)).toContain('a later CLI deploy without the -c is refused (the deployed record ' +
      'says on)');
  });

  it('names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean', () => {
    expect(() => workspacesNativeSwitch('true', true, 'b')).toThrow(/^Invalid "workspacesNative" in voc-datalake\/cdk/);
    expect(() => workspacesNativeSwitch({ b: 'yes' }, { b: 'yes' }, 'b'))
      .toThrow(/^Invalid "workspacesNative": \{"b": "yes"\} in voc-datalake\/cdk\.context\.json/);
  });

  it("reads cdk.context.json's own record, and none without the key or the file", () => {
    const dir = mkdtempSync(join(tmpdir(), 'voc-native-'));
    try {
      const file = join(dir, 'cdk.context.json');
      writeFileSync(file, JSON.stringify({ workspacesNative: RECORD }));
      expect(recordedWorkspacesNative(file)).toStrictEqual(RECORD);
      writeFileSync(file, JSON.stringify({ protectData: true }));
      expect(recordedWorkspacesNative(file)).toBeUndefined();
      expect(recordedWorkspacesNative(join(dir, 'absent.json'))).toBeUndefined();
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});

describe("the switch's deployed record, read from SSM", () => {
  const NAME = '/voc/projects/workspaces-native';
  const ON: DeployedRead = { kind: 'value', value: 'true', account: 'deployment' };
  /** bin/'s situation with the switch off, run by the CDK CLI with an account. */
  const OFF: DeployedRecordCheck = {
    on: false, prefix: undefined, account: '111111111111', region: 'us-east-1', bootstrapQualifier: undefined,
    viaCli: true,
  };
  const answering = (answer: DeployedRead): DeployedRecordReader => () => Promise.resolve(answer);
  const SET_PROFILE = "set AWS_PROFILE to the deploying account's profile (the CDK CLI's --profile is not passed to " +
    'the app), or export its credentials, then synthesize again.';

  it("fails a fresh checkout's synth (no record, no -c) whose read finds the switch deployed on", async () => {
    await expect(checkDeployedRecord(OFF, answering(ON))).rejects.toThrow(new RegExp(`^SSM parameter ${NAME} ` +
      "records the projects' switch on for the deployment without a prefix, deployed with -c workspacesNative=true, " +
      'but this synth has it off.*Keep it on: deploy with -c workspacesNative=true and record "workspacesNative": ' +
      `\\{"\\(no prefix\\)": true\\}.*delete the parameter first \\(aws ssm delete-parameter --name ${NAME}\\)\\.$`));
  });

  it("fails the synth when another account than the deployment's answers, found or not", async () => {
    for (const read of [{ kind: 'not-found', account: 'other' }, { ...ON, account: 'other' }] as const) {
      await expect(checkDeployedRecord(OFF, answering(read))).rejects.toThrow(`The read of SSM parameter ${NAME}, ` +
        "the projects' switch as deployed for the deployment without a prefix, was answered by another account " +
        "than the deployment's (the app's own credentials are not the deploying account's). A synth with the " +
        'switch off reads it to refuse turning a deployment born on workspaces off, so it stops here: ' + SET_PROFILE);
    }
  });

  it('fails the synth closed when the read fails, each cause with its remedy', async () => {
    const denied: DeployedRead = { kind: 'failed', error: 'AccessDeniedException: no', cause: 'denied' };
    await expect(checkDeployedRecord(OFF, answering(denied)))
      .rejects.toThrow("failed: AccessDeniedException: no. A synth with the switch off reads it to refuse turning a " +
        "deployment born on workspaces off, so it stops here: either the app's credentials are another account's " +
        "(set AWS_PROFILE to the deploying account's profile (the CDK CLI's --profile is not passed to the app), or " +
        'export its credentials), or they lack ssm:GetParameter on it (grant it), then synthesize again.');
    const throttled: DeployedRead = { kind: 'failed', error: 'ThrottlingException: x', cause: 'other' };
    await expect(checkDeployedRecord(OFF, answering(throttled)))
      .rejects.toThrow('stops here: retry once the error has passed (a throttle, the network); if it persists, ' +
        'check that the parameter holds a value and that the credentials have ssm:GetParameter on it, then ' +
        'synthesize again.');
    const expired: DeployedRead = { kind: 'failed', error: 'ExpiredTokenException: expired', cause: 'credentials' };
    await expect(checkDeployedRecord(OFF, answering(expired))).rejects.toThrow("stops here: the app's own " +
      "credentials were refused or could not be obtained: refresh them, or set AWS_PROFILE to the deploying " +
      "account's profile");
  });

  it("fails the synth closed when the app finds no usable credentials while the CLI has the account", async () => {
    await expect(checkDeployedRecord(OFF, answering({ kind: 'no-credentials' }))).rejects.toThrow("could not run: " +
      "the app's own AWS SDK found no usable credentials (none, an expired SSO session, an MFA profile it cannot " +
      "prompt for, a failed instance metadata read), while the CDK CLI has the deployment's account. A synth with " +
      'the switch off reads it to refuse turning a deployment born on workspaces off, so it stops here: ' +
      SET_PROFILE);
  });

  it('refuses a stored value other than "true", naming the parameter', async () => {
    await expect(checkDeployedRecord(OFF, answering({ kind: 'value', value: 'not-deployed', account: 'deployment' })))
      .rejects.toThrow(/^Invalid SSM parameter \/voc\/projects\/workspaces-native: "not-deployed"\. It holds "true"/);
  });

  it("reads the prefix's own parameter with the bootstrap's, and the deployment's not found goes ahead", async () => {
    const asked: DeployedRecordRequest[] = [];
    const read: DeployedRecordReader = (request) => {
      asked.push(request);
      return Promise.resolve({ kind: 'not-found', account: 'deployment' });
    };
    await expect(checkDeployedRecord({ ...OFF, prefix: 'b', bootstrapQualifier: 'q1' }, read)).resolves.toBeUndefined();
    await expect(checkDeployedRecord(OFF, read)).resolves.toBeUndefined();
    expect(asked).toStrictEqual([
      { parameterName: '/b-voc/projects/workspaces-native', region: 'us-east-1', account: '111111111111',
        bootstrapParameterName: '/cdk-bootstrap/q1/version' },
      { parameterName: NAME, region: 'us-east-1', account: '111111111111',
        bootstrapParameterName: '/cdk-bootstrap/hnb659fds/version' }]);
  });

  it("fails the synth when nothing confirms the answering account as the deployment's, saying why", async () => {
    const stops = 'A synth with the switch off reads it to refuse turning a deployment born on workspaces off, so it ' +
      'stops here: ';
    await expect(checkDeployedRecord(OFF, answering({ kind: 'not-found', account: 'unbootstrapped' }))).rejects.toThrow(
      `The read of SSM parameter ${NAME}, the projects' switch as deployed for the deployment without a prefix, ` +
      "found nothing, and nothing confirms the answering account as the deployment's: the CDK bootstrap's version " +
      `parameter is not there either. ${stops}this account and region are not bootstrapped, or the app's ` +
      'credentials are another account\'s: bootstrap with npm run cdk:bootstrap (which does not synthesize the app), ' +
      "or set AWS_PROFILE to the deployment's account's profile (the CDK CLI's --profile is not passed to the app), " +
      'then synthesize again.');
    await expect(checkDeployedRecord(OFF, answering({ kind: 'not-found', account: 'unreadable' }))).rejects.toThrow(
      `The read of SSM parameter ${NAME}, the projects' switch as deployed for the deployment without a prefix, ` +
      "found nothing, but the answering account could not be confirmed as the deployment's (the CDK bootstrap's " +
      `version parameter was not readable, and the credentials carry no account id). ${stops}set AWS_PROFILE to the ` +
      "deployment's account's profile (the CDK CLI's --profile is not passed to the app), grant the credentials " +
      'ssm:GetParameter on /cdk-bootstrap/* and on the parameter, or put the bootstrap qualifier in context ' +
      '(@aws-cdk/core:bootstrapQualifier), then synthesize again.');
  });

  it('says plainly that only the local record guards a CLI synth with no account', async () => {
    await expect(checkDeployedRecord({ ...OFF, account: undefined }, answering(ON))).resolves.toBe(
      `SSM parameter ${NAME}, the projects' switch as deployed for the deployment without a prefix, is UNKNOWN to ` +
      'this synth: it was not read, the CDK CLI having found no account (no credentials). Only ' +
      "voc-datalake/cdk.context.json's record guards it.");
  });

  it('reads nothing with the switch on or outside the CDK CLI, and names no account in any words', async () => {
    const asked: DeployedRecordRequest[] = [];
    const read: DeployedRecordReader = (request) => {
      asked.push(request);
      return Promise.resolve(ON);
    };
    const notes = [];
    for (const check of [{ ...OFF, on: true }, { ...OFF, viaCli: false }, { ...OFF, account: undefined }]) {
      notes.push(await checkDeployedRecord(check, read));
    }
    expect([asked, notes.map((note) => /\d{12}/.test(note ?? ''))]).toStrictEqual([[], [false, false, false]]);
  });

  it('writes the parameter only with the switch on, kept on a stack delete exactly when the tables are', () => {
    const written = (context: Record<string, unknown>, prefix: string | undefined, on: boolean): unknown[] => {
      const stack = new cdk.Stack(new cdk.App({ context }), 'Core');
      writeDeployedRecord(stack, prefix, on);
      return Object.values(Template.fromStack(stack).findResources('AWS::SSM::Parameter')).map((resource) =>
        z.object({ Properties: z.object({ Name: z.string(), Type: z.string(), Value: z.string() }),
          DeletionPolicy: z.string() }).parse(resource));
    };
    expect(written({}, undefined, true)).toStrictEqual([{ DeletionPolicy: 'RetainExceptOnCreate',
      Properties: { Name: NAME, Type: 'String', Value: DEPLOYED_ON } }]);
    expect(written({ protectData: 'false' }, 'b', true)).toStrictEqual([{ DeletionPolicy: 'Delete',
      Properties: { Name: '/b-voc/projects/workspaces-native', Type: 'String', Value: DEPLOYED_ON } }]);
    expect(written({}, undefined, false)).toStrictEqual([]);
  });

  it('names the parameter per deployment prefix, on its voc segment, and the bootstrap one per qualifier', () => {
    expect([undefined, 'b', 'team-a'].map((prefix) => workspacesNativeParameterName(prefix)))
      .toStrictEqual([NAME, '/b-voc/projects/workspaces-native', '/team-a-voc/projects/workspaces-native']);
    expect([undefined, '', 'q1', 7].map((qualifier) => bootstrapVersionParameterName(qualifier))).toStrictEqual([
      '/cdk-bootstrap/hnb659fds/version', '/cdk-bootstrap/hnb659fds/version', '/cdk-bootstrap/q1/version',
      '/cdk-bootstrap/hnb659fds/version']);
  });
});
