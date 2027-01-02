/**
 * Test support: the deployed record's read and VocCoreStack's (8.00.00's detection), answered without AWS, for a
 * whole-app synth (synth-app.ts `SynthOptions.deployedRead`). synthApp preloads this file into bin/'s process
 * (`node -r`) with the fake's answers in `VOC_FAKE_DEPLOYED_READ` (synth-app.ts `FAKE_DEPLOYED_READ_ENV`); it swaps
 * lib/utils/deployed-record-read.ts `deployedRecordReader.read` and `.describeStack` before bin/ runs. It imports no
 * product code itself: where the reader module does not exist and bin/ does not import it (an app that reads nothing,
 * such as the code before this read), it does nothing, so the synth runs as that app runs; where bin/ imports it and
 * it is missing, it fails loudly rather than let a real read happen.
 *
 * The stack read answers `stack` when given, else VocCoreStack found `UPDATE_COMPLETE` in the deployment's account (an
 * existing deployment), so a fake that names only a record models the deployments the read was first written for.
 *
 * Never loaded by a deploy: only synth-app.ts names it, and only with a fake.
 */
import { existsSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

import { z } from 'zod';

const READER = join(__dirname, '..', 'utils', 'deployed-record-read.ts');
const BIN = join(__dirname, '..', '..', 'bin', 'voc-datalake.ts');
const Account = z.enum(['deployment', 'other', 'unbootstrapped', 'unreadable']);
const Failure = z.object({ kind: z.literal('failed'), error: z.string(), cause: z.enum(['denied', 'credentials', 'other']) });
const NoCredentials = z.object({ kind: z.literal('no-credentials') });
const Answer = z.discriminatedUnion('kind', [
  z.object({ kind: z.literal('value'), value: z.string(), account: Account }),
  z.object({ kind: z.literal('not-found'), account: Account }),
  NoCredentials,
  Failure,
]);
const StackAnswer = z.discriminatedUnion('kind', [
  z.object({ kind: z.literal('found'), status: z.string(), account: z.enum(['deployment', 'other']) }),
  z.object({ kind: z.literal('not-found') }),
  NoCredentials,
  Failure,
]);
const FakeSchema = z.object({
  parameterName: z.string(),
  answer: Answer,
  stack: StackAnswer.default({ kind: 'found', status: 'UPDATE_COMPLETE', account: 'deployment' }),
});

/** The reader module's seam object (a parsed copy would patch nothing bin/ calls). */
function seamOf(): object {
  const loaded: unknown = createRequire(__filename)(READER);
  const reader: unknown = typeof loaded === 'object' && loaded !== null
    ? Reflect.get(loaded, 'deployedRecordReader') : undefined;
  if (typeof reader !== 'object' || reader === null) throw new Error(`${READER} exports no deployedRecordReader`);
  return reader;
}

const raw = process.env.VOC_FAKE_DEPLOYED_READ;
if (raw !== undefined && !existsSync(READER) && readFileSync(BIN, 'utf8').includes('deployed-record-read')) {
  throw new Error(`${READER} is missing, but bin/ reads through it: no fake can stand in, so nothing synthesizes`);
}
if (raw !== undefined && existsSync(READER)) {
  const fake = FakeSchema.parse(JSON.parse(raw));
  const reader = seamOf();
  Reflect.set(reader, 'read', ({ parameterName }: { parameterName: string }) => Promise.resolve(
    parameterName === fake.parameterName ? fake.answer : { kind: 'not-found', account: 'deployment' }));
  Reflect.set(reader, 'describeStack', () => Promise.resolve(fake.stack));
}
