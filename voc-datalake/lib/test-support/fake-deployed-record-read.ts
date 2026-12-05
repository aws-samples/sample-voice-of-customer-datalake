/**
 * Test support: the deployed record's read, answered without AWS, for a whole-app synth (synth-app.ts
 * `SynthOptions.deployedRead`). synthApp preloads this file into bin/'s process (`node -r`) with the fake's answer in
 * `VOC_FAKE_DEPLOYED_READ` (synth-app.ts `FAKE_DEPLOYED_READ_ENV`); it swaps lib/utils/deployed-record-read.ts
 * `deployedRecordReader.read` before bin/ runs. It imports no product code itself: where the reader module does not
 * exist and bin/ does not import it (an app that reads nothing, such as the code before this read), it does
 * nothing, so the synth runs as that app runs; where bin/ imports it and it is missing, it fails loudly rather than
 * let a real read happen.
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
const Answer = z.discriminatedUnion('kind', [
  z.object({ kind: z.literal('value'), value: z.string(), account: Account }),
  z.object({ kind: z.literal('not-found'), account: Account }),
  z.object({ kind: z.literal('no-credentials') }),
  z.object({ kind: z.literal('failed'), error: z.string(), cause: z.enum(['denied', 'credentials', 'other']) }),
]);
const FakeSchema = z.object({ parameterName: z.string(), answer: Answer });

const raw = process.env.VOC_FAKE_DEPLOYED_READ;
if (raw !== undefined && !existsSync(READER) && readFileSync(BIN, 'utf8').includes('deployed-record-read')) {
  throw new Error(`${READER} is missing, but bin/ reads through it: no fake can stand in, so nothing synthesizes`);
}
if (raw !== undefined && existsSync(READER)) {
  const fake = FakeSchema.parse(JSON.parse(raw));
  // The module's own seam object, patched in place (a parsed copy would patch nothing bin/ calls).
  const loaded: unknown = createRequire(__filename)(READER);
  const reader: unknown = typeof loaded === 'object' && loaded !== null
    ? Reflect.get(loaded, 'deployedRecordReader') : undefined;
  if (typeof reader !== 'object' || reader === null) throw new Error(`${READER} exports no deployedRecordReader`);
  Reflect.set(reader, 'read', ({ parameterName }: { parameterName: string }) => Promise.resolve(
    parameterName === fake.parameterName ? fake.answer : { kind: 'not-found', account: 'deployment' }));
}
