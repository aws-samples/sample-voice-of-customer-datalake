/**
 * lib/utils/engineering-workspace-record.ts: the engineering scope's deployed record, written with the flag and read
 * back by every synth the CDK CLI runs (a fake read here: no test calls AWS). Once a deploy recorded an id, a synth
 * without it or with another stops; an untrusted read stops too. The whole app's: lib/app-engineering-workspace.test.ts.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import {
  checkEngineeringWorkspaceRecord, engineeringWorkspaceParameterName, writeEngineeringWorkspaceRecord,
  type EngineeringWorkspaceCheck,
} from './engineering-workspace-record';
import type { DeployedRead, DeployedRecordReader, DeployedRecordRequest } from './workspaces-native';

const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB';
/** The unprefixed deployment's parameter, written out: the oracle. */
const NAME = '/voc/migration/engineering-workspace';
/** bin/'s situation without the flag, run by the CDK CLI with an account. */
const UNSCOPED: EngineeringWorkspaceCheck = {
  id: undefined, prefix: undefined, account: '111111111111', region: 'us-east-1', bootstrapQualifier: undefined,
  viaCli: true,
};
const SCOPED: EngineeringWorkspaceCheck = { ...UNSCOPED, id: WORKSPACE_ID };
const answering = (answer: DeployedRead): DeployedRecordReader => () => Promise.resolve(answer);
const holding = (value: string): DeployedRecordReader =>
  answering({ kind: 'value', value, account: 'deployment' });

describe("the engineering scope's deployed record, read from SSM", () => {
  it('stops a synth without the flag once a deploy recorded an id (a dropped flag), naming the way back', async () => {
    await expect(checkEngineeringWorkspaceRecord(UNSCOPED, holding(WORKSPACE_ID))).rejects.toThrow(new RegExp(
      `^SSM parameter ${NAME} records the engineering agents' workspace ${WORKSPACE_ID} for the deployment without a ` +
      `prefix, deployed with -c engineeringWorkspace=${WORKSPACE_ID}, but this synth has none:.*Keep it: deploy with ` +
      `-c engineeringWorkspace=${WORKSPACE_ID}.*delete the parameter first \\(aws ssm delete-parameter --name ` +
      `${NAME}\\)\\.$`));
  });

  it('stops a synth with another id', async () => {
    await expect(checkEngineeringWorkspaceRecord({ ...SCOPED, id: OTHER_ID }, holding(WORKSPACE_ID)))
      .rejects.toThrow(`but this synth names ${OTHER_ID}`);
  });

  it("goes ahead with the recorded id, and on the deployment's own not found with or without one", async () => {
    await expect(checkEngineeringWorkspaceRecord(SCOPED, holding(WORKSPACE_ID))).resolves.toBeUndefined();
    for (const check of [UNSCOPED, SCOPED]) {
      await expect(checkEngineeringWorkspaceRecord(check, answering({ kind: 'not-found', account: 'deployment' })))
        .resolves.toBeUndefined();
    }
  });

  it('refuses a stored value that is not a workspace id', async () => {
    await expect(checkEngineeringWorkspaceRecord(UNSCOPED, holding('default')))
      .rejects.toThrow(`Invalid SSM parameter ${NAME}: "default".`);
  });

  it('fails closed on every read it cannot trust, with or without the flag', async () => {
    const untrusted: DeployedRead[] = [
      { kind: 'not-found', account: 'other' }, { kind: 'value', value: WORKSPACE_ID, account: 'other' },
      { kind: 'not-found', account: 'unbootstrapped' }, { kind: 'not-found', account: 'unreadable' },
      { kind: 'no-credentials' }, { kind: 'failed', error: 'AccessDeniedException: no', cause: 'denied' },
      { kind: 'failed', error: 'ExpiredTokenException: x', cause: 'credentials' },
      { kind: 'failed', error: 'ThrottlingException: x', cause: 'other' }];
    for (const check of [UNSCOPED, SCOPED]) {
      for (const read of untrusted) {
        await expect(checkEngineeringWorkspaceRecord(check, answering(read)), JSON.stringify(read))
          .rejects.toThrow(new RegExp(`^The read of SSM parameter ${NAME}, the engineering agents' workspace as ` +
            'deployed for the deployment without a prefix, .*so it stops here: .*, then synthesize again\\.$'));
      }
    }
  });

  // jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
  it("reads the prefix's own parameter with the bootstrap's, and nothing outside the CDK CLI", async () => {
    const asked: DeployedRecordRequest[] = [];
    const read: DeployedRecordReader = (request) => {
      asked.push(request);
      return Promise.resolve({ kind: 'not-found', account: 'deployment' });
    };
    await checkEngineeringWorkspaceRecord({ ...SCOPED, prefix: 'b', bootstrapQualifier: 'q1' }, read);
  // jscpd:ignore-end of the accepted pair
    await checkEngineeringWorkspaceRecord({ ...SCOPED, viaCli: false }, read);
    expect(asked).toStrictEqual([{ parameterName: '/b-voc/migration/engineering-workspace', region: 'us-east-1',
      account: '111111111111', bootstrapParameterName: '/cdk-bootstrap/q1/version' }]);
  });

  it('says plainly that only the local record guards a CLI synth with no account', async () => {
    await expect(checkEngineeringWorkspaceRecord({ ...UNSCOPED, account: undefined }, holding(WORKSPACE_ID)))
      .resolves.toMatch(new RegExp(`^SSM parameter ${NAME}, .* is UNKNOWN to this synth: .*Only ` +
        "voc-datalake/cdk\\.context\\.json's record guards it\\.$"));
  });

  it('writes the parameter only with the flag, kept on a stack delete exactly when the tables are', () => {
    const written = (context: Record<string, unknown>, prefix: string | undefined, id: string | undefined) => {
      const stack = new cdk.Stack(new cdk.App({ context }), 'Core');
      // jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
      writeEngineeringWorkspaceRecord(stack, prefix, id);
      return Object.values(Template.fromStack(stack).findResources('AWS::SSM::Parameter')).map((resource) =>
        z.object({ Properties: z.object({ Name: z.string(), Type: z.string(), Value: z.string() }),
          DeletionPolicy: z.string() }).parse(resource));
    };
    expect(written({}, undefined, WORKSPACE_ID)).toStrictEqual([{ DeletionPolicy: 'RetainExceptOnCreate',
      // jscpd:ignore-end of the accepted pair
      Properties: { Name: NAME, Type: 'String', Value: WORKSPACE_ID } }]);
    expect(written({ protectData: 'false' }, 'b', WORKSPACE_ID)).toStrictEqual([{ DeletionPolicy: 'Delete',
      Properties: { Name: '/b-voc/migration/engineering-workspace', Type: 'String', Value: WORKSPACE_ID } }]);
    expect(written({}, undefined, undefined)).toStrictEqual([]);
  });

  it('names the parameter per deployment prefix, on its voc segment', () => {
    expect([undefined, 'b', 'team-a'].map((prefix) => engineeringWorkspaceParameterName(prefix)))
      .toStrictEqual([NAME, '/b-voc/migration/engineering-workspace', '/team-a-voc/migration/engineering-workspace']);
  });
});
