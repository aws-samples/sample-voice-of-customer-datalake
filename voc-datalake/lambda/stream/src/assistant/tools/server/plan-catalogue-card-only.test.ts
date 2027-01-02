/**
 * plan_catalogue's description says what its list leaves out (7.273.00's follow-up): since 7.273.00 a card-only write
 * (plan/schema.ts CARD_ONLY_WRITE_TOOLS) is not listed, while the description still said only that the tools listed
 * exist, so a model reading it could take an unlisted card write for one that does not exist.
 */
import { describe, expect, it } from 'vitest';
import { CARD_ONLY_WRITE_TOOLS } from '../../plan/schema.js';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const admin = fakeContext('home', {}, { isAdmin: true });

describe('plan_catalogue says a card-only write is not listed', () => {
  it('says so in its description, and lists none', async () => {
    const description = serverTool(fakeDeps(), 'plan_catalogue').spec.toolSpec?.description ?? '';
    const content = (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, admin)).content;
    const listed = [...CARD_ONLY_WRITE_TOOLS].filter((name) => content.includes(`- ${name} |`));
    expect([description.includes('A write made only on its own card is never a plan step, so it is not listed here.'), listed])
      .toStrictEqual([true, []]);
  });
});
