/**
 * A test's title is one string literal in the streaming Lambda too (7.617.00). The package's whole config, linting
 * a spec of its own, reports a title built with `+` (eslint-rules/joined-test-title.mjs) beside the swallowed-rejection
 * ban, as the feature gate's scanner keeps only the first of joined literals.
 */
import { resolve } from 'node:path';
import { ESLint } from 'eslint';
import { describe, expect, it } from 'vitest';

const STREAM = resolve(__dirname, '..');
// This spec's own path, so the type-aware rules find the text's file in the package's tsconfig.
const SPEC = resolve(__dirname, 'eslint-joined-titles.test.ts');

async function restrictedSyntax(code: string): Promise<string[]> {
  const [result] = await new ESLint({ cwd: STREAM }).lintText(code, { filePath: SPEC });
  return (result?.messages ?? []).filter((m) => m.ruleId === 'no-restricted-syntax').map((m) => m.message);
}

describe("the streaming Lambda's spec files", () => {
  it('report a joined title, naming the scanner, and a swallowed rejection beside it', async () => {
    const code = "it('a joined ' + 'title', () => {});\nPromise.resolve().catch(() => {});\n";
    const reported = await restrictedSyntax(code);
    expect(reported).toStrictEqual([
      expect.stringContaining('scripts/feature_gate/jsscan.py'), expect.stringContaining('swallows the rejection'),
    ]);
  });

  it('leave one literal alone', async () => {
    expect(await restrictedSyntax("it('one title', () => {});\n")).toStrictEqual([]);
  });
});
