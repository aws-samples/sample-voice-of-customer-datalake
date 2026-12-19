/**
 * A test's title is one string literal in the CDK too (7.617.00). eslint.config.mjs's spec block refuses a
 * title built with `+` (eslint-rules/joined-test-title.mjs), as the feature gate's scanner keeps only the
 * first of joined literals, and keeps the swallowed-rejection ban beside it. Linted through the config as
 * it resolves for a spec file.
 */
import { join, resolve } from 'node:path';
import { ESLint, Linter } from 'eslint';
import { describe, expect, it } from 'vitest';

const PACKAGE = resolve(__dirname, '..');
const linter = new Linter({ configType: 'flat' });

function isRuleEntry(value: unknown): value is Linter.RuleEntry {
  return Array.isArray(value);
}

/** The `no-restricted-syntax` setting eslint.config.mjs gives `path` (relative to the package), as it resolves. */
async function restrictedSyntaxFor(path: string): Promise<Linter.RuleEntry> {
  const eslint = new ESLint({ cwd: PACKAGE, overrideConfigFile: join(PACKAGE, 'eslint.config.mjs') });
  const config: unknown = await eslint.calculateConfigForFile(join(PACKAGE, path));
  const entry: unknown = typeof config === 'object' && config !== null && 'rules' in config
    && typeof config.rules === 'object' && config.rules !== null && 'no-restricted-syntax' in config.rules
    ? config.rules['no-restricted-syntax'] : undefined;
  if (!isRuleEntry(entry)) throw new TypeError(`no no-restricted-syntax setting for ${path}`);
  return entry;
}

function reported(entry: Linter.RuleEntry, code: string): string[] {
  return linter.verify(code, [{ rules: { 'no-restricted-syntax': entry } }]).map((message) => message.message);
}

describe("the CDK's config, as it resolves for a spec", () => {
  it('refuses a joined title, naming the scanner', async () => {
    const entry = await restrictedSyntaxFor('lib/x.test.ts');
    expect(reported(entry, "it('a joined ' + 'title', () => {})"))
      .toStrictEqual([expect.stringContaining('scripts/feature_gate/jsscan.py')]);
  });

  it('leaves one literal alone', async () => {
    const entry = await restrictedSyntaxFor('lib/x.test.ts');
    expect(reported(entry, "it('one title', () => {})")).toStrictEqual([]);
  });

  it('keeps the swallowed-rejection ban beside it', async () => {
    const entry = await restrictedSyntaxFor('lib/x.test.ts');
    expect(reported(entry, 'p.catch(() => {})').length).toBeGreaterThan(0);
  });
});
