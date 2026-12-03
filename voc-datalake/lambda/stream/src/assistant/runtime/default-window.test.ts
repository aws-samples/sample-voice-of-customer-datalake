/**
 * A request with no page window (a scheduled or API run: the browser always sends its own) gets ONE default
 * window: the system prompt describes the window the tools read. They used to differ (the prompt said 7 days, the
 * tools read 30), so the assistant described a window its tools never read.
 */
import { describe, expect, it } from 'vitest';
import { fakeContext, fakeDeps, serverTool } from '../tools/test-fixtures.js';
import { windowQuery } from '../tools/server/common.js';
import type { AssistantRunContext } from '../types.js';
import { buildDynamicPrompt } from './system-prompt.js';

const NOW = new Date('2026-03-01T12:00:00Z');
const PROPS = { page: { kind: 'home', path: '/' } } as const;

/** The days the prompt describes for a request with no window. */
function promptDays(): number | undefined {
  const text = buildDynamicPrompt({ page: { kind: 'home', path: '/' }, props: PROPS, isAdmin: false, now: NOW });
  const match = /the last (\d+) days/u.exec(text);
  return match === null ? undefined : Number(match[1]);
}

describe('the default analysis window', () => {
  it('is the same number in the prompt and in a tool’s query, and the browser’s own (14 days)', () => {
    const toolDays = windowQuery({ props: PROPS } as unknown as AssistantRunContext).days;
    expect({ prompt: promptDays(), tools: toolDays }).toStrictEqual({ prompt: 14, tools: 14 });
  });

  it('is the window search_feedback reads when the page sends none', async () => {
    const seen: unknown[] = [];
    const deps = fakeDeps({
      'GET /feedback/access': { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] },
    }, { searchFeedback: (_input, context) => { seen.push(context.days); return Promise.resolve({ items: [], formatted: 'none' }); } });
    await serverTool(deps, 'search_feedback').execute({ query: 'refunds' }, fakeContext('home'));
    expect(seen).toStrictEqual([promptDays()]);
  });
});
