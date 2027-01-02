/**
 * Test support: a fixture stack's template synthesized once per vitest run for each distinct input and read by every
 * file that asks (synth-cache.ts says what keeps it the template the file would have synthesized). Apart from
 * synth-cache.ts so the per-file setup (cdk-tmpdir.setup.ts), which imports that module, loads no assertions library.
 */
import { Template } from 'aws-cdk-lib/assertions';

import { sharedJson } from './synth-cache';

/** `synth()`'s template, built once per run for `kind` of `args` (everything `synth` varies on). */
export function sharedTemplate(kind: string, args: unknown, synth: () => Template): Template {
  const read = sharedJson(kind, args, () => ({ template: synth().toJSON() }));
  return read === undefined ? synth() : Template.fromJSON(read('template'));
}
