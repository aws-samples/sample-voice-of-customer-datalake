/**
 * plan_catalogue names each tool's arguments (the Mac's rerun at 4bd8925fe, 2026-12-03 22:05: in every build case the
 * first plan_lookup guessed `find_app_store_app {query}`, refused as "name: expected string, received undefined;
 * Unrecognized key: query", as the catalogue gave only a tool's first sentence). Each line ends with the tool's own
 * argument names, in its schema's order, an optional one marked `?`; a tool with none says so.
 */
import { describe, expect, it } from 'vitest';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const admin = fakeContext('home', {}, { isAdmin: true });

/** The catalogue line of `name`, as an administrator reads it. */
async function lineOf(name: string): Promise<string | undefined> {
  const content = (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, admin)).content;
  return content.split('\n').find((line) => line.startsWith(`- ${name} |`));
}

describe('plan_catalogue names each tool’s arguments', () => {
  it('ends find_app_store_app’s line with name, then its optional platforms and country', async () => {
    expect((await lineOf('find_app_store_app'))?.endsWith(' | args: name, platforms?, country?')).toBe(true);
  });

  it('says a tool takes no arguments when it takes none', async () => {
    expect((await lineOf('list_scrapers'))?.endsWith(' | args: none')).toBe(true);
  });

  it('tells plan_lookup’s caller that the listed names are what args takes', () => {
    const spec = serverTool(fakeDeps(), 'plan_lookup').spec.toolSpec;
    expect(spec?.description).toContain('the names its plan_catalogue line lists after "args:"');
  });
});
