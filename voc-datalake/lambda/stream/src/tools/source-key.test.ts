import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import { admitsItem, categoryScopeResponseSchema, toCategoryScope } from './category-scope.js';
import { sourceKey, sourceKeyOrName } from './source-key.js';

// The cases lambda/shared/source_keys.py and the web app pin too (read at run time: outside this package's rootDir).
const CasesSchema = z.object({ cases: z.array(z.object({ input: z.string(), output: z.string().nullable() })) });
// lambda/stream/src/tools -> voc-datalake/schemas; built from static parts only, so a fixed repo file.
const casesPath = join(dirname(fileURLToPath(import.meta.url)), '../../../../schemas/source-key-cases.json');
const { cases } = CasesSchema.parse(JSON.parse(readFileSync(casesPath, 'utf8')));

describe('sourceKey', () => {
  it.each(cases)('keys "$input" as $output', ({ input, output }) => {
    expect(sourceKey(input)).toBe(output ?? undefined);
  });

  it('leaves a name with no key as it is', () => {
    expect(sourceKeyOrName('!!!')).toBe('!!!');
  });
});

describe('a source named outside the id format falls on one side of every rule (8.00.00)', () => {
  const BASE = { all: true, categories: [], sources_all: false, sources: [], sources_denied: [] };
  const forms = ['Shop Reviews', 'shop_reviews'].map((name) => ({ category: 'billing', source_platform: name }));

  function admittedFor(body: Record<string, unknown>): boolean[] {
    const scope = toCategoryScope(categoryScopeResponseSchema.parse({ ...BASE, ...body }));
    return forms.map((item) => admitsItem(scope, item));
  }

  it('is hidden under either form when its key is restricted', () => {
    expect(admittedFor({ source_rule: 'deny', sources_denied: ['shop_reviews'] })).toStrictEqual([false, false]);
  });

  it('is shown under either form when its key is granted', () => {
    expect(admittedFor({ source_rule: 'allow', sources: ['shop_reviews'] })).toStrictEqual([true, true]);
  });

  it('is untouched by the rule of another source', () => {
    expect(admittedFor({ source_rule: 'deny', sources_denied: ['web'] })).toStrictEqual([true, true]);
    expect(admittedFor({ source_rule: 'allow', sources: ['web'] })).toStrictEqual([false, false]);
  });
});
