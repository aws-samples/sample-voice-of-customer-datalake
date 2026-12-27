/**
 * Every console line of a stream or plan-step invocation names its workspace and an e2e request's test run
 * (lib/log-tags.ts; 8.00.00, G8 and G242): the Python side's `workspace_id` (lambda/shared/usage_meter.py) and
 * `test_run` (lambda/shared/e2e_tag.py) tags, the same names and the same token rule.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { carriedRunId, e2eRunId, TEST_RUN_KEY, taggedLine, WORKSPACE_TAG, withLogTags } from './log-tags.js';
import { attributeFrom, resetAttribution } from './usage-meter.js';

const PYTHON_SHARED = join(__dirname, '../../../shared');
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const CHROME = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36';

const uaEvent = (userAgent: string) => ({ headers: { 'User-Agent': userAgent } });

describe('LOCKSTEP with the Python tags', () => {
  it('uses the names the log views and the sweep read', () => {
    expect(readFileSync(join(PYTHON_SHARED, 'e2e_tag.py'), 'utf8')).toContain(`TEST_RUN_KEY = '${TEST_RUN_KEY}'`);
    expect(readFileSync(join(PYTHON_SHARED, 'system_log_scope.py'), 'utf8')).toContain('WORKSPACE_TAG: Final = WORKSPACE_FIELD');
    expect(readFileSync(join(PYTHON_SHARED, 'workspace_ids.py'), 'utf8')).toContain(`WORKSPACE_FIELD: Final = '${WORKSPACE_TAG}'`);
  });

  it('reads the token by the same rule and bound', () => {
    const python = readFileSync(join(PYTHON_SHARED, 'e2e_tag.py'), 'utf8');
    expect(python).toContain(String.raw`_E2E_TOKEN = re.compile(r'(?:\A|[ \t])voc-e2e/([A-Za-z0-9._-]{1,64})(?=[ \t]|\Z)')`);
    expect(python).toContain('_MAX_USER_AGENT_CHARS = 2048');
    expect(python).toContain(String.raw`_RUN_ID = re.compile(r'[A-Za-z0-9._-]{1,64}')`);
  });
});

describe('carriedRunId (lambda/shared/e2e_tag.py carried_run_id: a direct invoke\'s run id, whole)', () => {
  it.each(['e2e-20261010T080000Z', 's1-1717.a_b', 'a'.repeat(64)])('reads %s', (runId) => {
    expect(carriedRunId({ plan_id: 'pl_0123456789ab', test_run: runId })).toBe(runId);
  });

  it.each([
    '', 'a'.repeat(65), 'bad$id', 'a;rm', 'abc/def', 'abc\nforged', 'abc\n', ' abc', 'voc-e2e/abc', 7, null,
  ])('drops %j', (value) => {
    expect(carriedRunId({ test_run: value })).toBeUndefined();
  });

  it('reads nothing from an event without one, nor from its User-Agent', () => {
    expect(carriedRunId({ plan_id: 'pl_0123456789ab' })).toBeUndefined();
    expect(carriedRunId(uaEvent('voc-e2e/abc'))).toBeUndefined();
    expect(carriedRunId('not an event')).toBeUndefined();
  });
});

describe('e2eRunId (the cases of lambda/shared/test/test_e2e_tag.py)', () => {
  it.each([
    [`${CHROME} voc-e2e/e2e-20261010T080000Z`, 'e2e-20261010T080000Z'],
    ['node voc-e2e/1717171717171', '1717171717171'],
    ['voc-e2e/s1-1717.a_b', 's1-1717.a_b'],
    [`voc-e2e/${'a'.repeat(64)}`, 'a'.repeat(64)],
  ])('reads a valid token in %s', (userAgent, expected) => {
    expect(e2eRunId(uaEvent(userAgent))).toBe(expected);
  });

  it.each([
    CHROME, 'voc-e2e/', `voc-e2e/${'a'.repeat(65)}`, 'voc-e2e/bad$id', 'voc-e2e/a;rm', 'xvoc-e2e/abc', 'voc-e2e/abc/def',
    'voc-e2e/abc\nforged', `${'x'.repeat(3000)} voc-e2e/abc`,
  ])('ignores %s', (userAgent) => {
    expect(e2eRunId(uaEvent(userAgent))).toBeUndefined();
  });

  it('reads the header by any case and in multiValueHeaders', () => {
    expect(e2eRunId({ headers: { 'user-agent': 'voc-e2e/abc' } })).toBe('abc');
    expect(e2eRunId({ headers: null, multiValueHeaders: { 'USER-AGENT': ['voc-e2e/abc'] } })).toBe('abc');
  });

  it('reads nothing from an event without headers or with a header that is not text', () => {
    expect(e2eRunId({ plan_id: 'pl_0123456789ab' })).toBeUndefined();
    expect(e2eRunId('not an event')).toBeUndefined();
    expect(e2eRunId({ headers: { 'User-Agent': 7 } })).toBeUndefined();
  });
});

describe('taggedLine', () => {
  beforeEach(resetAttribution);

  it("turns a text line into one JSON object, with the runtime's level and the invocation's attribution", () => {
    expect(JSON.parse(taggedLine('warn', ['Saved %d of %s', 2, 'three']))).toStrictEqual({
      message: 'Saved 2 of three', level: 'WARN', workspace_id: 'UNATTRIBUTED',
    });
    attributeFrom({ 'voc:workspace': WS });
    expect(JSON.parse(taggedLine('error', [new TypeError('bad shape')]))).toMatchObject({
      message: expect.stringContaining('TypeError: bad shape'), level: 'ERROR', workspace_id: WS,
    });
  });

  it("keeps a JSON line's own fields, its own tags included, and adds the ones it does not name", () => {
    attributeFrom({});
    expect(JSON.parse(taggedLine('log', [JSON.stringify({ message: 'invocation_cost', cpu_ms: 1 })]))).toStrictEqual({
      message: 'invocation_cost', cpu_ms: 1, level: 'INFO', workspace_id: 'DEPLOYMENT',
    });
    expect(JSON.parse(taggedLine('log', [JSON.stringify({ voice: 'x', workspace_id: WS })]))).toMatchObject({
      workspace_id: WS,
    });
  });

  it('formats several arguments, or one that is a JSON array, as text', () => {
    expect(JSON.parse(taggedLine('info', ['{"a":1}', 'more'])).message).toBe('{"a":1} more');
    expect(JSON.parse(taggedLine('info', ['[1,2]'])).message).toBe('[1,2]');
  });
});

describe('withLogTags', () => {
  beforeEach(resetAttribution);
  afterEach(() => { vi.restoreAllMocks(); });

  it("tags each line of the invocation with the workspace current when it is written, and the request's test run", async () => {
    const log = vi.spyOn(console, 'log').mockImplementation(() => {});
    const wrapped = withLogTags((_event: unknown) => {
      console.log('before the claims');
      attributeFrom({ 'voc:workspace': WS });
      console.log('after the claims');
      return Promise.resolve('done');
    });
    expect(await wrapped(uaEvent('node voc-e2e/run-1'))).toBe('done');
    expect(log.mock.calls.map(([line]): unknown => JSON.parse(String(line)))).toStrictEqual([
      { message: 'before the claims', level: 'INFO', workspace_id: 'UNATTRIBUTED', test_run: 'run-1' },
      { message: 'after the claims', level: 'INFO', workspace_id: WS, test_run: 'run-1' },
    ]);
  });

  it("reads the run id where it is told to: a direct invoke's event, never its User-Agent then", async () => {
    const log = vi.spyOn(console, 'log').mockImplementation(() => {});
    const wrapped = withLogTags((_event: unknown) => { console.log('a step'); return Promise.resolve(); },
      { runIdOf: carriedRunId });
    await wrapped({ test_run: 'run-2' });
    await wrapped(uaEvent('voc-e2e/run-3'));
    const lines = log.mock.calls.map(([line]): unknown => JSON.parse(String(line)));
    expect(lines[0]).toHaveProperty('test_run', 'run-2');
    expect(lines[1]).not.toHaveProperty('test_run');
  });

  it('gives an untagged request after a tagged one no test run', async () => {
    const info = vi.spyOn(console, 'info').mockImplementation(() => {});
    const wrapped = withLogTags((_event: unknown) => { console.info('a line'); return Promise.resolve(); });
    await wrapped(uaEvent('voc-e2e/run-1'));
    await wrapped({ headers: { 'User-Agent': CHROME } });
    const lines = info.mock.calls.map(([line]): unknown => JSON.parse(String(line)));
    expect(lines[0]).toHaveProperty('test_run', 'run-1');
    expect(lines[1]).not.toHaveProperty('test_run');
  });

  it('puts the console back exactly, also when the handler throws, and tags nothing after', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    const failing = withLogTags((_event: unknown): Promise<void> => {
      console.warn('failing');
      return Promise.reject(new Error('the run failed'));
    });
    await expect(failing({})).rejects.toThrow('the run failed');
    expect(console.warn).toBe(warn);
    console.warn('outside an invocation');
    expect(warn.mock.calls.map(([line]) => String(line))).toStrictEqual([
      JSON.stringify({ message: 'failing', level: 'WARN', workspace_id: 'UNATTRIBUTED' }),
      'outside an invocation',
    ]);
  });
});
