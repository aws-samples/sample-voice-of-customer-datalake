/**
 * lib/utils/deployed-record-read.ts: SSM GetParameter's answers mapped to `DeployedRead`, with whose account answered,
 * through a fake client, and the real SSM adapter (`ssmParameterClient`) through a canned request handler and fixed
 * credentials (no test calls AWS). The verdict on each answer: workspaces-native.test.ts; through bin/:
 * app-workspaces-native.test.ts.
 */
import { Readable } from 'node:stream';

import type { SSMClientConfig } from '@aws-sdk/client-ssm';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import {
  readDeployedRecord, readStack, ssmParameterClient, type ParameterClient, type StackClient,
} from './deployed-record-read';

const NAME = '/voc/projects/workspaces-native';
const BOOTSTRAP = '/cdk-bootstrap/hnb659fds/version';
const ACCOUNT = '111111111111';
const OTHER = '222222222222';
const REQUEST = { parameterName: NAME, region: 'us-east-1', account: ACCOUNT, bootstrapParameterName: BOOTSTRAP };
const arnIn = (account: string, name: string): string => `arn:aws:ssm:us-east-1:${account}:parameter${name}`;

interface World {
  /** Each parameter's value and ARN; an Error a read of it throws; absent: not found. */
  readonly parameters?: Record<string, { value?: string; arn?: string } | Error>;
  /** The account id the credentials carry; an Error resolving them throws. */
  readonly carried?: string | Error;
}

/** A client over `world`, keeping the names it was asked and how often it was destroyed. */
function client(world: World): ParameterClient & { asked: string[]; destroyed: number } {
  const fake = {
    asked: new Array<string>(),
    destroyed: 0,
    getParameter(name: string) {
      fake.asked.push(name);
      const found = world.parameters?.[name];
      if (found instanceof Error) return Promise.reject(found);
      return Promise.resolve(found === undefined ? undefined : { value: found.value, arn: found.arn });
    },
    credentialsAccount() {
      return world.carried instanceof Error ? Promise.reject(world.carried) : Promise.resolve(world.carried);
    },
    destroy(): void {
      fake.destroyed += 1;
    },
  };
  return fake;
}

function named(name: string, message: string): Error {
  const error = new Error(message);
  error.name = name;
  return error;
}

describe('readDeployedRecord', () => {
  it("answers the value, its ARN's account the deployment's, and destroys the client", async () => {
    const ssm = client({ parameters: { [NAME]: { value: 'true', arn: arnIn(ACCOUNT, NAME) } } });
    await expect(readDeployedRecord(REQUEST, ssm))
      .resolves.toStrictEqual({ kind: 'value', value: 'true', account: 'deployment' });
    expect([ssm.asked, ssm.destroyed]).toStrictEqual([[NAME], 1]);
  });

  it("confirms a not found by the bootstrap parameter's ARN, the carried account id only when it is unreadable",
    async () => {
      const bootstrapped = client({ parameters: { [BOOTSTRAP]: { value: '30', arn: arnIn(ACCOUNT, BOOTSTRAP) } } });
      await expect(readDeployedRecord(REQUEST, bootstrapped))
        .resolves.toStrictEqual({ kind: 'not-found', account: 'deployment' });
      expect(bootstrapped.asked).toStrictEqual([NAME, BOOTSTRAP]);
      const unreadable = client({ carried: ACCOUNT,
        parameters: { [BOOTSTRAP]: named('AccessDeniedException', 'no') } });
      await expect(readDeployedRecord(REQUEST, unreadable))
        .resolves.toStrictEqual({ kind: 'not-found', account: 'deployment' });
    });

  it('answers unbootstrapped for a missing bootstrap parameter, whatever account id the credentials carry',
    async () => {
      await expect(readDeployedRecord(REQUEST, client({ carried: ACCOUNT })))
        .resolves.toStrictEqual({ kind: 'not-found', account: 'unbootstrapped' });
    });

  it("never lets a carried account id (a stray AWS_ACCOUNT_ID) speak over another account's ARN", async () => {
    const dev = client({ carried: ACCOUNT,
      parameters: { [BOOTSTRAP]: { value: '30', arn: arnIn(OTHER, BOOTSTRAP) } } });
    await expect(readDeployedRecord(REQUEST, dev)).resolves.toStrictEqual({ kind: 'not-found', account: 'other' });
    const found = client({ carried: ACCOUNT, parameters: { [NAME]: { value: 'true', arn: arnIn(OTHER, NAME) } } });
    await expect(readDeployedRecord(REQUEST, found))
      .resolves.toStrictEqual({ kind: 'value', value: 'true', account: 'other' });
  });

  it('tells an unbootstrapped answering account from an unreadable bootstrap parameter when nothing names it',
    async () => {
      await expect(readDeployedRecord(REQUEST, client({})))
        .resolves.toStrictEqual({ kind: 'not-found', account: 'unbootstrapped' });
      const deniedBootstrap = client({ parameters: { [BOOTSTRAP]: named('AccessDeniedException', 'no') } });
      await expect(readDeployedRecord(REQUEST, deniedBootstrap))
        .resolves.toStrictEqual({ kind: 'not-found', account: 'unreadable' });
      await expect(readDeployedRecord(REQUEST, client({ parameters: { [NAME]: { value: 'true' } } })))
        .resolves.toStrictEqual({ kind: 'value', value: 'true', account: 'unreadable' });
  });

  it('answers no credentials for an exhausted chain, and a credentials failure for any other resolution error',
    async () => {
      await expect(readDeployedRecord(REQUEST, client({ carried: named('CredentialsProviderError', 'expired') })))
        .resolves.toStrictEqual({ kind: 'no-credentials' });
      const refusedRole = client({
        carried: named('AccessDenied', `not authorized to assume arn:aws:iam::${OTHER}:role/r`),
      });
      await expect(readDeployedRecord(REQUEST, refusedRole)).resolves.toStrictEqual({
        kind: 'failed', error: 'AccessDenied: not authorized to assume <arn>', cause: 'credentials' });
    });

  it('answers failed for anything else, by cause, with no ARN or account id in the words', async () => {
    const denial = named('AccessDeniedException', `User: arn:aws:sts::${ACCOUNT}:assumed-role/r/s is not authorized ` +
      `on ${ACCOUNT} with AKIAABCDEFGHIJKLMNOP`);
    await expect(readDeployedRecord(REQUEST, client({ parameters: { [NAME]: denial } }))).resolves.toStrictEqual({
      kind: 'failed', error: 'AccessDeniedException: User: <arn> is not authorized on <account> with <access key>',
      cause: 'denied' });
    await expect(readDeployedRecord(REQUEST, client({ parameters: { [NAME]: named('ExpiredTokenException', 'old') } })))
      .resolves.toStrictEqual({ kind: 'failed', error: 'ExpiredTokenException: old', cause: 'credentials' });
    await expect(readDeployedRecord(REQUEST, client({ parameters: { [NAME]: named('ThrottlingException', 'slow') } })))
      .resolves.toStrictEqual({ kind: 'failed', error: 'ThrottlingException: slow', cause: 'other' });
    await expect(readDeployedRecord(REQUEST, client({ parameters: { [NAME]: {} } })))
      .resolves.toStrictEqual({ kind: 'failed', error: 'GetParameter answered without a value', cause: 'other' });
  });
});

describe('readStack', () => {
  const STACK_REQUEST = { stackName: 'VocCoreStack', region: 'us-east-1', account: ACCOUNT };
  const stackIdIn = (account: string): string =>
    `arn:aws:cloudformation:us-east-1:${account}:stack/VocCoreStack/0a1b2c3d`;
  /** A client answering `answer` (an Error: thrown), keeping how often it was destroyed. */
  function stackClient(answer: { status?: string; stackId?: string } | Error | undefined):
    StackClient & { destroyed: number } {
    const answered = (): Promise<{ status: string | undefined; stackId: string | undefined } | undefined> => {
      if (answer instanceof Error) return Promise.reject(answer);
      return Promise.resolve(answer === undefined ? undefined : { status: answer.status, stackId: answer.stackId });
    };
    const fake = {
      destroyed: 0,
      describeStack: answered,
      destroy(): void {
        fake.destroyed += 1;
      },
    };
    return fake;
  }

  it("answers the status, its stack id's account the deployment's or another's, and destroys the client", async () => {
    const ours = stackClient({ status: 'UPDATE_COMPLETE', stackId: stackIdIn(ACCOUNT) });
    await expect(readStack(STACK_REQUEST, ours))
      .resolves.toStrictEqual({ kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' });
    expect(ours.destroyed).toBe(1);
    await expect(readStack(STACK_REQUEST, stackClient({ status: 'CREATE_COMPLETE', stackId: stackIdIn(OTHER) })))
      .resolves.toStrictEqual({ kind: 'found', status: 'CREATE_COMPLETE', account: 'other' });
  });

  it('answers not found for no stack of the name', async () => {
    await expect(readStack(STACK_REQUEST, stackClient(undefined))).resolves.toStrictEqual({ kind: 'not-found' });
  });

  it('answers failed for a stack without a status or an id, and for an error, by cause', async () => {
    await expect(readStack(STACK_REQUEST, stackClient({ stackId: stackIdIn(ACCOUNT) }))).resolves.toStrictEqual({
      kind: 'failed', error: 'DescribeStacks answered without a status or a stack id', cause: 'other' });
    await expect(readStack(STACK_REQUEST, stackClient(named('AccessDenied', `on ${ACCOUNT}`))))
      .resolves.toStrictEqual({ kind: 'failed', error: 'AccessDenied: on <account>', cause: 'denied' });
    await expect(readStack(STACK_REQUEST, stackClient(named('CredentialsProviderError', 'none'))))
      .resolves.toStrictEqual({ kind: 'no-credentials' });
  });
});

/** A request handler answering every GetParameter by its name from `answers` (status and JSON body; SSM speaks
 *  awsJson1_1), and the names it was asked. */
function cannedHandler(answers: Record<string, { status: number; body: unknown }>): {
  handler: NonNullable<SSMClientConfig['requestHandler']>; asked: string[];
} {
  const asked: string[] = [];
  const handler: NonNullable<SSMClientConfig['requestHandler']> = {
    handle(request: { body?: unknown }) {
      const { Name: name } = z.object({ Name: z.string() }).parse(JSON.parse(String(request.body)));
      asked.push(name);
      const answer = answers[name] ?? { status: 400, body: { __type: 'ParameterNotFound', message: 'none' } };
      return Promise.resolve({ response: {
        statusCode: answer.status,
        headers: { 'content-type': 'application/x-amz-json-1.1' },
        body: Readable.from([Buffer.from(JSON.stringify(answer.body))]),
      } });
    },
    updateHttpClientConfig: () => undefined,
    httpHandlerConfigs: () => ({}),
    destroy: () => undefined,
  };
  return { handler, asked };
}

describe('ssmParameterClient, the real SSM adapter through a canned request handler', () => {
  const credentials = { accessKeyId: 'AKIDEXAMPLE', secretAccessKey: 'secret', accountId: OTHER };

  it("maps a found parameter's value and ARN, ParameterNotFound, and the credentials' account id", async () => {
    const { handler, asked } = cannedHandler({ [NAME]: { status: 200, body: { Parameter: { Name: NAME,
      Type: 'String', Value: 'true', ARN: arnIn(ACCOUNT, NAME) } } } });
    const ssm = ssmParameterClient('us-east-1', { requestHandler: handler, credentials });
    await expect(ssm.getParameter(NAME)).resolves.toStrictEqual({ value: 'true', arn: arnIn(ACCOUNT, NAME) });
    await expect(ssm.getParameter(BOOTSTRAP)).resolves.toBeUndefined();
    await expect(ssm.credentialsAccount()).resolves.toBe(OTHER);
    expect(asked).toStrictEqual([NAME, BOOTSTRAP]);
    ssm.destroy();
  });

  it('reads through readDeployedRecord end to end: the ARN decides over the carried account id', async () => {
    const { handler } = cannedHandler({ [NAME]: { status: 200, body: { Parameter: { Name: NAME, Type: 'String',
      Value: 'true', ARN: arnIn(ACCOUNT, NAME) } } } });
    await expect(readDeployedRecord(REQUEST, ssmParameterClient('us-east-1', { requestHandler: handler, credentials })))
      .resolves.toStrictEqual({ kind: 'value', value: 'true', account: 'deployment' });
  });
});
