/**
 * The search engine's own window when its caller names none (neither the model's `days` nor the page's): the stream's
 * one default (assistant/contract.ts DEFAULT_WINDOW_DAYS, 7.266.00), the window the prompt describes. core.ts always
 * passes a window today; this pins the engine's fallback for any other caller.
 */
import { describe, expect, it } from 'vitest';
import { DEFAULT_WINDOW_DAYS } from '../assistant/contract.js';
import { createDateAwareDocClient, runSearch } from './feedback-test-fixtures.js';

/** How many day partitions one search walks with `contextDays` from the page (none: undefined). A count, not the
 *  dates: the walks read the clock apart, so a run across midnight would shift every date but no count. */
async function daysWalked(contextDays: number | undefined): Promise<number> {
  const { client, queriedDates } = createDateAwareDocClient({});
  await runSearch(client, { query: 'late' }, contextDays === undefined ? {} : { days: contextDays });
  return queriedDates.length;
}

describe('the search engine with no window named', () => {
  it('walks the stream\'s default window, as a page naming it would, and not 30 days', async () => {
    const none = await daysWalked(undefined);
    expect(none).toBe(await daysWalked(DEFAULT_WINDOW_DAYS));
    expect(none).not.toBe(await daysWalked(30));
  });
});
