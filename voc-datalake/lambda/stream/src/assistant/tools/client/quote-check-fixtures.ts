/**
 * The `update_document` and `create_document` cards' quote check (8.00.00 Q5, REVIEW-3 documents-01): what both
 * `prepare` specs share (update-document-quote-check.test.ts, create-document-quote-check.test.ts).
 */
import { expect, it } from 'vitest';
import { clientToolLookup, fakeContext, fakeDeps, type FakeDeps } from '../test-fixtures.js';

/** The page both specs run on, and the text the route answers as checked. */
const QUOTE_CHECK_CTX = fakeContext('project', { projectId: 'proj_1' });
export const CHECKED = 'They said "slow checkout" (illustrative quote).';
/** What a failed route's invoke throws. */
class RouteDown extends Error {}

/** One character past the tool's content bound (MAX_CONTENT_CHARS, project.ts). */
const TOO_LONG = 'x'.repeat(200_001);

interface Prepared {
  deps: FakeDeps;
  run: Promise<unknown>;
}

/** A spec's `prepare`: the card's prepare run with its invoker answering from `routes`. */
export type PrepareFn = (routes: Record<string, unknown>) => Prepared;

/** `tool`'s `prepare` of `args` on `QUOTE_CHECK_CTX`, its invoker answering from `routes`. */
export function quoteCheckPrepare(tool: string, args: Record<string, unknown>): PrepareFn {
  return (routes: Record<string, unknown>): Prepared => {
    const deps = fakeDeps(routes);
    const found = clientToolLookup(deps)(tool);
    if (found.prepare === undefined) throw new TypeError(`${tool} has no prepare`);
    return { deps, run: found.prepare(args, QUOTE_CHECK_CTX) };
  };
}

/** The card's arguments once `prepare` ran with `route` answering `answer`, the calls it made, as (method,
 *  resource, body), and who the first was made as. */
export async function preparedWith(prepare: PrepareFn, route: string, answer: Record<string, unknown>):
  Promise<{ args: unknown; calls: unknown[][]; sub: string | undefined }> {
  const { deps, run } = prepare({ [route]: answer });
  const args = await run;
  return { args, calls: deps.calls.map(({ call }) => [call.method, call.resource, call.body]), sub: deps.calls[0]?.sub };
}

/** What `preparedWith` gives when the card checked `args` on `resource` as the caller: its arguments with the
 *  checked text, one POST of the draft, made as the caller. */
export function checkedAsTheCaller(resource: string, args: Record<string, unknown>) {
  return {
    args: { ...args, content: CHECKED },
    calls: [['POST', resource, { content: args.content }]],
    sub: QUOTE_CHECK_CTX.claims.sub,
  };
}

/** The refusals both cards share: a checked text past the card's bound (`answer` with that content) and a failed route. */
export function itRefusesTooLongTextAndAFailedRoute(prepare: PrepareFn, route: string,
  answer: Record<string, unknown>): void {
  it('refuses a checked text longer than the card allows', async () => {
    await expect(prepare({ [route]: { ...answer, content: TOO_LONG } }).run).rejects.toThrow(/not valid/);
  });

  it('refuses when the route fails', async () => {
    await expect(prepare({ [route]: new RouteDown('down') }).run).rejects.toThrow('down');
  });
}
