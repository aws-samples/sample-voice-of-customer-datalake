/**
 * The AWS calls the CDK app makes at synth (3h-S12a-2a's follow-up, lib/utils/workspaces-native.ts
 * `checkDeployedRecord`; 8.00.00's detection, lib/utils/workspaces-native-detect.ts): SSM GetParameter of the
 * projects' switch's deployed record and, only when the switch is detected and that record is not there, CloudFormation
 * DescribeStacks of VocCoreStack (`readStack`, below), each with the app's own credentials (the SDK's default chain)
 * in the deployment's region, 3 s to connect and 5 s per attempt, three attempts. Nothing is cached.
 *
 * Whose account answered decides whether "not found" means anything. ARNs first, since they name the account that
 * answered: the found parameter's, else the CDK bootstrap's version parameter's (every bootstrapped account and
 * region holds one, so its absence means "unbootstrapped", whatever the credentials claim); only when that parameter
 * could not be read, the account id the credentials carry (SSO, an assumed role, `AWS_ACCOUNT_ID`), which a stray
 * variable beside another account's keys could set. None of those: unconfirmed
 * (`unbootstrapped` when the bootstrap's parameter is not there, `unreadable` when it could not be read). No
 * STS call: GetCallerIdentity needs a client this app does not depend on.
 *
 * The answers, as `DeployedRead`: the value, or `ParameterNotFound`, each with whose account answered; the credential
 * chain giving nothing usable (`CredentialsProviderError`), no credentials; any other error, failed, by cause (a
 * denial; the credentials refused or not obtained, a role assumption included; anything else). Account ids and ARNs
 * never reach the words.
 *
 * `deployedRecordReader.read` and `.describeStack` are the seam: bin/ calls them through the object, and
 * lib/test-support/fake-deployed-record-read.ts (preloaded by synth-app.ts, never by a deploy) swaps them, so no test
 * calls AWS.
 */
import { GetParameterCommand, ParameterNotFound, SSMClient, type SSMClientConfig } from '@aws-sdk/client-ssm';

import type { AnsweringAccount, DeployedRead, DeployedRecordRequest } from './workspaces-native';
import type { StackRead, StackRequest } from './workspaces-native-detect';

/** One attempt's limits, in milliseconds. */
const CONNECTION_TIMEOUT_MS = 3000;
const REQUEST_TIMEOUT_MS = 5000;
/** Errors whose cause is the credentials themselves: refused as expired or invalid. */
const CREDENTIAL_ERRORS = ['ExpiredTokenException', 'ExpiredToken', 'InvalidClientTokenId',
  'UnrecognizedClientException', 'InvalidSignatureException', 'SignatureDoesNotMatch'];

/** What the reader needs of an SSM client, so a test hands in its own. */
export interface ParameterClient {
  /** The parameter's value and ARN; undefined when it does not exist. */
  getParameter(name: string): Promise<{ value: string | undefined; arn: string | undefined } | undefined>;
  /** The account id the resolved credentials carry, if any. */
  credentialsAccount(): Promise<string | undefined>;
  destroy(): void;
}

/** An SSM client in `region` (`config`: a test's request handler and credentials; else the SDK's defaults). */
export function ssmParameterClient(region: string, config: Partial<SSMClientConfig> = {}): ParameterClient {
  const client = new SSMClient({ region, maxAttempts: 3,
    requestHandler: { connectionTimeout: CONNECTION_TIMEOUT_MS, requestTimeout: REQUEST_TIMEOUT_MS }, ...config });
  return {
    async getParameter(name) {
      try {
        const { Parameter: parameter } = await client.send(new GetParameterCommand({ Name: name }));
        return { value: parameter?.Value, arn: parameter?.ARN };
      } catch (error) {
        if (error instanceof ParameterNotFound) return undefined;
        throw error;
      }
    },
    async credentialsAccount() {
      return (await client.config.credentials()).accountId;
    },
    destroy: () => client.destroy(),
  };
}

/** The account an SSM parameter's ARN names (`arn:<partition>:ssm:<region>:<account>:parameter/…`). */
function accountOf(arn: string | undefined): string | undefined {
  const account = arn?.split(':')[4];
  return account === '' ? undefined : account;
}

function answering(expected: string, found: string): AnsweringAccount {
  return found === expected ? 'deployment' : 'other';
}

/** The error's name and message for the refusal's words, without an ARN, an account id or an access key id. */
function described(error: unknown): string {
  const text = error instanceof Error ? `${error.name}: ${error.message}` : String(error);
  return text.replace(/arn:[\w-]*:[^\s"',;)]*/g, '<arn>').replace(/\b\d{12}\b/g, '<account>')
    .replace(/\b(?:AKIA|ASIA)[A-Z0-9]{16}\b/g, '<access key>');
}

const isNamed = (error: unknown, names: readonly string[]): boolean =>
  error instanceof Error && names.includes(error.name);

/** What the bootstrap's version parameter says of the answering account: its account (from the ARN), or why it names
 *  none: not there, or not readable (it only confirms, so its error is no failure of the read). */
type BootstrapAnswer = { readonly account: string } | 'missing' | 'unreadable';

async function bootstrapAccount(client: ParameterClient, name: string): Promise<BootstrapAnswer> {
  try {
    const found = await client.getParameter(name);
    if (found === undefined) return 'missing';
    const account = accountOf(found.arn);
    return account === undefined ? 'unreadable' : { account };
  } catch {
    return 'unreadable';
  }
}

/** The credentials' resolution: their account id, or what stopped it (none usable; anything else, a refused role
 *  assumption among them, is a credentials failure). */
async function credentialsOf(client: ParameterClient): Promise<{ account: string | undefined } | DeployedRead> {
  try {
    return { account: await client.credentialsAccount() };
  } catch (error) {
    if (isNamed(error, ['CredentialsProviderError'])) return { kind: 'no-credentials' };
    return { kind: 'failed', error: described(error), cause: 'credentials' };
  }
}

/** Whose answer `named` (an account, or none) is, for `expected` (the deployment's); none: `unreadable`. */
function accountFor(expected: string, named: string | undefined): AnsweringAccount {
  return named === undefined ? 'unreadable' : answering(expected, named);
}

/** A found parameter's answer: its value, and the account its ARN names (the carried id when it names none). */
function foundAnswer(record: { value: string | undefined; arn: string | undefined }, expected: string,
  carried: string | undefined): DeployedRead {
  if (record.value === undefined) {
    return { kind: 'failed', error: 'GetParameter answered without a value', cause: 'other' };
  }
  return { kind: 'value', value: record.value, account: accountFor(expected, accountOf(record.arn) ?? carried) };
}

/** A "not found": whose account answered. A missing bootstrap parameter is never the deploying account's (it is always
 *  bootstrapped), whatever account id the credentials carry; that id confirms only when the parameter is unreadable. */
function notFoundAnswer(bootstrap: BootstrapAnswer, expected: string, carried: string | undefined): DeployedRead {
  if (bootstrap === 'missing') return { kind: 'not-found', account: 'unbootstrapped' };
  const named = bootstrap === 'unreadable' ? carried : bootstrap.account;
  return { kind: 'not-found', account: accountFor(expected, named) };
}

/** A read's error, by cause. */
function failureOf(error: unknown): Extract<DeployedRead, { kind: 'no-credentials' | 'failed' }> {
  if (isNamed(error, ['CredentialsProviderError'])) return { kind: 'no-credentials' };
  let cause: 'denied' | 'credentials' | 'other' = 'other';
  if (isNamed(error, ['AccessDeniedException', 'AccessDenied'])) cause = 'denied';
  else if (isNamed(error, CREDENTIAL_ERRORS)) cause = 'credentials';
  return { kind: 'failed', error: described(error), cause };
}

/** Read the deployed record for `request` with `client` (by default an SSM client in its region). */
export async function readDeployedRecord(request: DeployedRecordRequest,
  client: ParameterClient = ssmParameterClient(request.region)): Promise<DeployedRead> {
  try {
    const credentials = await credentialsOf(client);
    if ('kind' in credentials) return credentials;
    const record = await client.getParameter(request.parameterName);
    if (record !== undefined) return foundAnswer(record, request.account, credentials.account);
    return notFoundAnswer(await bootstrapAccount(client, request.bootstrapParameterName), request.account,
      credentials.account);
  } catch (error) {
    return failureOf(error);
  } finally {
    client.destroy();
  }
}

// ── VocCoreStack's existence, from CloudFormation (lib/utils/workspaces-native-detect.ts) ───────────────────────────

/** What the stack read needs of a CloudFormation client, so a test hands in its own. */
export interface StackClient {
  /** The stack's status and id; undefined when no stack has the name. */
  describeStack(name: string): Promise<{ status: string | undefined; stackId: string | undefined } | undefined>;
  destroy(): void;
}

/** CloudFormation's answer to a DescribeStacks of a name no stack has (`ValidationError`, "... does not exist"). */
function isMissingStack(error: unknown): boolean {
  return error instanceof Error && error.name === 'ValidationError' && error.message.includes('does not exist');
}

/** A CloudFormation client in `region`, with the SSM client's limits and the SDK's default credentials. Imported when
 *  first asked, so a synth that never detects the switch never loads it. */
async function cloudFormationStackClient(region: string): Promise<StackClient> {
  const { CloudFormationClient, DescribeStacksCommand } = await import('@aws-sdk/client-cloudformation');
  const client = new CloudFormationClient({ region, maxAttempts: 3,
    requestHandler: { connectionTimeout: CONNECTION_TIMEOUT_MS, requestTimeout: REQUEST_TIMEOUT_MS } });
  return {
    async describeStack(name) {
      try {
        const { Stacks: stacks } = await client.send(new DescribeStacksCommand({ StackName: name }));
        const stack = stacks?.[0];
        return stack === undefined ? undefined : { status: stack.StackStatus, stackId: stack.StackId };
      } catch (error) {
        if (isMissingStack(error)) return undefined;
        throw error;
      }
    },
    destroy: () => client.destroy(),
  };
}

/** Read VocCoreStack for `request` with `client` (by default a CloudFormation client in its region): a found stack's
 *  status, with whether its id's ARN names the deployment's account. */
export async function readStack(request: StackRequest, client?: StackClient): Promise<StackRead> {
  let opened: StackClient | undefined;
  try {
    opened = client ?? await cloudFormationStackClient(request.region);
    const stack = await opened.describeStack(request.stackName);
    if (stack === undefined) return { kind: 'not-found' };
    if (stack.status === undefined || stack.stackId === undefined) {
      return { kind: 'failed', error: 'DescribeStacks answered without a status or a stack id', cause: 'other' };
    }
    return { kind: 'found', status: stack.status, account: accountOf(stack.stackId) === request.account
      ? 'deployment' : 'other' };
  } catch (error) {
    return failureOf(error);
  } finally {
    opened?.destroy();
  }
}

/** The readers bin/ calls; a test preload replaces `read` and `describeStack`. */
export const deployedRecordReader: {
  read: (request: DeployedRecordRequest) => Promise<DeployedRead>;
  describeStack: (request: StackRequest) => Promise<StackRead>;
} = {
  read: (request) => readDeployedRecord(request),
  describeStack: (request) => readStack(request),
};
