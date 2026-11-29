/**
 * What the specs of a deploy-time seed with an inline Python handler (core-auth.ts createInlineSeed) share: a file of
 * the repository read as text, and the inline functions of a template whose logical id starts with a prefix.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

const InlineFunctionSchema = z.object({
  Properties: z.object({ Code: z.object({ ZipFile: z.string().optional() }), Handler: z.string() }),
});

/** A file of the repository (voc-datalake/), read as UTF-8 text. */
export const repoFile = (...parts: string[]): string => readFileSync(join(__dirname, '..', '..', ...parts), 'utf-8');

/** The properties of every `AWS::Lambda::Function` of `template` whose logical id starts with `idPrefix`. */
export function inlineFunctions(template: Template, idPrefix: string): z.infer<typeof InlineFunctionSchema>['Properties'][] {
  return Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => id.startsWith(idPrefix))
    .map(([, resource]) => InlineFunctionSchema.parse(resource).Properties);
}
