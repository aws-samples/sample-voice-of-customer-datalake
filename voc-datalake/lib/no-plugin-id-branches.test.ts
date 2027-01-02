/**
 * TENETS.md tenet 5 (8.00.00): platform code never branches on a plugin's id. What the platform does for a source is
 * a capability its manifest declares (lib/plugin-capabilities.ts, `lambda/stream/src/plugin-capabilities.ts`), so a
 * new plugin gets the behaviour by declaring it and a renamed one keeps it.
 *
 * This guard reads every TypeScript file the platform deploys or builds (the stacks, the CDK app, the web app, the
 * assistant's Lambda) and fails on a string literal (quoted or a template without substitutions, comments aside)
 * whose whole text is a bundled plugin's id. Allowed: each plugin's own folder (`plugins/<id>/`, never read here) and
 * the manifest generator (scripts/generate-manifests.ts, which writes the ids into the generated tables and names
 * none itself); tests and their fixtures, which name ids to pin behaviour. lambda/shared/test/
 * test_no_plugin_id_branches.py holds the Python side to the same rule. No other allowance: a finding is fixed by a
 * capability, never listed here.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import ts from 'typescript';
import { describe, expect, it } from 'vitest';
import { PLUGINS_DIR, bundledPlugins } from './plugin-capabilities';

const ROOT = join(__dirname, '..');
/** The deployed and built TypeScript: the stacks, the CDK app, the web app and the assistant's Lambda. */
const SCOPES = ['lib', 'bin', 'frontend/src', 'lambda/stream/src'];
/** Tests, their fixtures and support, and anything installed or built. */
const NOT_PLATFORM = /(^|\/)(node_modules|dist|cdk\.out|test-support|__tests__|test)\/|\.(test|spec)\.tsx?$|-fixtures\.tsx?$|\.d\.ts$/;

const PLUGIN_IDS: ReadonlySet<string> = new Set(bundledPlugins().map((plugin) => plugin.id));

function* sourceFiles(dir: string): Generator<string> {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    const rel = relative(ROOT, path);
    if (NOT_PLATFORM.test(rel) || NOT_PLATFORM.test(`${rel}/`)) continue;
    if (statSync(path).isDirectory()) yield* sourceFiles(path);
    else if (/\.tsx?$/.test(name)) yield path;
  }
}

/** Each string literal of `text` (a file named `name`) whose text is a plugin id, as `[line, id]`. */
function literalIds(text: string, name: string): Array<[number, string]> {
  const file = ts.createSourceFile(name, text, ts.ScriptTarget.Latest, true,
    name.endsWith('.tsx') ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const found: Array<[number, string]> = [];
  const visit = (node: ts.Node): void => {
    if ((ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) && PLUGIN_IDS.has(node.text)) {
      found.push([file.getLineAndCharacterOfPosition(node.getStart(file)).line + 1, node.text]);
    }
    ts.forEachChild(node, visit);
  };
  visit(file);
  return found;
}

/** {@link literalIds} of the file at `path`, as `file:line id`. */
function namedIds(path: string): string[] {
  return literalIds(readFileSync(path, 'utf8'), path).map(([line, id]) => `${relative(ROOT, path)}:${line} ${id}`);
}

describe('platform code names no plugin id (TENETS.md tenet 5)', () => {
  it('reads the bundled plugins (the guard guards something)', () => {
    expect(PLUGIN_IDS.size).toBeGreaterThan(0);
    expect(statSync(PLUGINS_DIR).isDirectory()).toBe(true);
  });

  it.each(SCOPES)('no string literal under %s is a plugin id: declare a manifest capability instead', (scope) => {
    const files = [...sourceFiles(join(ROOT, scope))];
    expect(files.length).toBeGreaterThan(0);
    expect(files.flatMap(namedIds)).toStrictEqual([]);
  });

  it('finds an id where one is named, comments and longer names aside', () => {
    const [id = ''] = [...PLUGIN_IDS];
    const probe = `// ${id}\nconst a = '${id}'\nconst b = \`${id}\`\nconst c = '${id}_x'\n`;
    expect(literalIds(probe, 'probe.ts')).toStrictEqual([[2, id], [3, id]]);
  });
});
