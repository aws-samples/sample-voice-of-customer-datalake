/**
 * Test fixtures for bedrock/model-override.ts's specs (imported by them only): the models they pick, a DynamoDB
 * document-client double answering each GetCommand by the partition key it reads, and the reads of one fill of the
 * deployment's model settings.
 */
import type { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';
import { vi, type Mock } from 'vitest';

export const OPUS55 = 'global.anthropic.claude-opus-5-5';
export const SONNET55 = 'global.anthropic.claude-sonnet-5-5';
export const SONNET46 = 'global.anthropic.claude-sonnet-4-6';
export const HAIKU55 = 'global.anthropic.claude-haiku-5-5';
export const HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0';

/** The double's `send`: one command in, its answer out. */
type Send = Mock<(command: unknown) => Promise<unknown>>;

interface DocClientLike {
  send: Send;
}

function isDocClient(client: DocClientLike): client is DocClientLike & DynamoDBDocumentClient {
  return typeof client.send === 'function';
}

/** A doc-client double built without `as` type assertions, whose `send` is `send`. */
export function docClientOf(send: Send): DynamoDBDocumentClient & DocClientLike {
  const double: DocClientLike = { send };
  if (!isDocClient(double)) throw new TypeError('test double is not send-able');
  return double;
}

/** The partition key a GetCommand reads. */
export function pkOf(command: unknown): unknown {
  const input: unknown = Reflect.get(Object(command), 'input');
  return Reflect.get(Object(Reflect.get(Object(input), 'Key')), 'pk');
}

/** A doc-client double answering each read with `answer` of the partition key it reads. */
export function docClientAnswering(answer: (pk: unknown) => Promise<unknown>): DynamoDBDocumentClient & DocClientLike {
  return docClientOf(vi.fn((command: unknown) => answer(pkOf(command))));
}

/** The input of every command `client` was sent, in order. */
export function sentInputs(client: DocClientLike): unknown[] {
  return client.send.mock.calls.map(([command]): unknown => Reflect.get(Object(command), 'input'));
}

/** The reads of one fill of the deployment's model settings from table `agg`, in order: its picks, the default pinned
 *  at deploy, then the model check's verdicts. */
export const DEPLOYMENT_READS = [
  { TableName: 'agg', Key: { pk: 'SETTINGS#model', sk: 'config' } },
  { TableName: 'agg', Key: { pk: 'SETTINGS#model_default', sk: 'config' } },
  { TableName: 'agg', Key: { pk: 'SETTINGS#model_check', sk: 'current' } },
];
