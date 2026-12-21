/**
 * The model check in the streaming assistant. The chat is a run: when no model of its walk passes the check, it is
 * refused before any model call (after its membership check), with the check's words and the code `model_unavailable`
 * (so the chat shows its own words and a link to Administration -> AI models), counted `ModelRefused`; a pick that
 * stopped passing runs on the walk's first model (the chat default's line, newest first), counted `ModelCheckFall` and
 * logged once per container; the attachments' swap is judged after it; the capacity walk takes only usable models; with
 * no check, every model.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it, vi } from 'vitest';
import { EventType } from '@ag-ui/core';
import { CUSTOM_MODELS_ENV } from '../../bedrock/custom-models.js';
import { NO_MODEL, type Verdicts } from '../../bedrock/model-pick.js';
import type { SessionStore } from '../session/store.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant } from './run.js';
import { bedrockEvents, failingStream, lambdaEvent, recordingEmitter, runBody, streamOf } from './__fixtures__/fakes.js';
import { harness, quietModelRuns, run, type Harness } from './__fixtures__/harness.js';
import { FIXTURE_WS, membershipOf } from './__fixtures__/membership.js';

quietModelRuns();

const SONNET55 = 'global.anthropic.claude-sonnet-5-5';
const SONNET5 = 'global.anthropic.claude-sonnet-5';
const SONNET46 = 'global.anthropic.claude-sonnet-4-6';
const HAIKU55 = 'global.anthropic.claude-haiku-5-5';
const HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0';
const OPUS55 = 'global.anthropic.claude-opus-5-5';
const EVERY_CHAT_MODEL = [SONNET55, SONNET5, SONNET46, HAIKU55, HAIKU45];
/** A custom model of the CDK's fixture registry that the chat may run, and that reads no attachments. */
const LLAMA = 'us.meta.llama3-3-70b-instruct-v1:0';
const REGISTRY = readFileSync(join(__dirname, '..', '..', '..', '..', '..', 'lib', 'test-support', 'custom-models-env.json'),
  'utf8');

/** Every Bedrock call by model: a model in `failing` is throttled, the others answer. */
function triedModels(h: Harness, failing: readonly string[] = []): string[] {
  const tried: string[] = [];
  h.deps.converse = (params) => {
    const model = params.modelId ?? '';
    tried.push(model);
    if (failing.includes(model)) return failingStream(Object.assign(new Error('busy'), { name: 'ThrottlingException' }));
    return streamOf(bedrockEvents({ text: `answer from ${model}` }));
  };
  return tried;
}

function checked(h: Harness, verdicts: Verdicts): void {
  h.deps.checkVerdicts = () => Promise.resolve(verdicts);
}

interface CountLine {
  _aws: { CloudWatchMetrics: { Metrics: { Name: string }[] }[] };
  Surface: unknown;
}

/** The model check's counts written (EMF lines naming a Deployment): [metric, surface] each. */
function counts(): [string, unknown][] {
  return vi.mocked(console.log).mock.calls
    .map(([line]) => (typeof line === 'string' && line.includes('"Deployment"') ? JSON.parse(line) as CountLine : null))
    .filter((entry): entry is CountLine => entry !== null)
    .map((entry) => [entry._aws.CloudWatchMetrics[0]?.Metrics[0]?.Name ?? '', entry.Surface]);
}

describe('runAssistant — the model check', () => {
  it('refuses the run before any model call when no model of its walk passes, with its words and code', async () => {
    const h = harness([]);
    const tried = triedModels(h);
    checked(h, Object.fromEntries(EVERY_CHAT_MODEL.map((model) => [model, false])));
    const events = await run(runBody(), h);
    const error = events.find((event) => event.type === EventType.RUN_ERROR);
    expect([tried, error && Reflect.get(error, 'message'), error && Reflect.get(error, 'code'), counts()]).toStrictEqual([
      [], NO_MODEL, 'model_unavailable', [['ModelRefused', 'chat']]]);
  });

  it('logs a refused run at info, as a designed refusal, never as a failed run', async () => {
    const info = vi.spyOn(console, 'info').mockImplementation(() => undefined);
    const h = harness([]);
    triedModels(h);
    checked(h, Object.fromEntries(EVERY_CHAT_MODEL.map((model) => [model, false])));
    await run(runBody(), h);
    const refused = info.mock.calls.filter(([line]) => typeof line === 'string' && line.startsWith('Assistant run'));
    expect([refused, vi.mocked(console.error).mock.calls]).toStrictEqual([
      [['Assistant run refused: NoModelAvailableError (no model of its walk passes the model check)']], []]);
  });

  it('runs a pick that stopped passing on the chat default\'s line, newest first, counted as a fall', async () => {
    const h = harness([]);
    const tried = triedModels(h);
    checked(h, { [SONNET55]: false });
    const events = await run(runBody(), h);
    // (the run starts on the walk's model, the one it shows the client, never the pick the check fails)
    const context = events.find((event) => event.type === EventType.CUSTOM);
    expect([tried, counts(), context && Reflect.get(Reflect.get(context, 'value') as object, 'model')])
      .toStrictEqual([[SONNET5], [['ModelCheckFall', 'chat']], SONNET5]);
  });

  it('moves a pick off the default\'s line onto the chat default\'s line, not its own', async () => {
    const h = harness([]);
    const tried = triedModels(h);
    h.deps.resolveModel = () => Promise.resolve(OPUS55);
    checked(h, { [OPUS55]: false });
    await run(runBody(), h);
    expect([tried, counts()]).toStrictEqual([[SONNET55], [['ModelCheckFall', 'chat']]]);
  });

  it('judges the model the attachments\' swap sends, not the pick it swapped', async () => {
    vi.stubEnv(CUSTOM_MODELS_ENV, REGISTRY);
    try {
      const h = harness([]);
      const tried = triedModels(h);
      h.deps.resolveModel = () => Promise.resolve(LLAMA);
      checked(h, { [LLAMA]: false });
      const image = { type: 'image', source: { type: 'data', value: 'aGk=', mimeType: 'image/png' } };
      await run(runBody({ messages: [{ id: 'u1', role: 'user', content: [{ type: 'text', text: 'see' }, image] }] }), h);
      expect([tried, counts()]).toStrictEqual([[SONNET55], []]);
    } finally {
      vi.unstubAllEnvs();
    }
  });

  it('logs a fall once per container and counts it every run', async () => {
    const info = vi.spyOn(console, 'info').mockImplementation(() => undefined);
    const h = harness([]);
    triedModels(h);
    h.deps.resolveModel = () => Promise.resolve(SONNET46);
    checked(h, { [SONNET46]: false });
    await run(runBody(), h);
    await run(runBody(), h);
    const falls = info.mock.calls.filter(([line]) => typeof line === 'string' && line.startsWith('Model check:'));
    expect([falls, counts()]).toStrictEqual([
      [[`Model check: ${SONNET46} does not pass; the chat runs on ${SONNET55}`]],
      [['ModelCheckFall', 'chat'], ['ModelCheckFall', 'chat']],
    ]);
  });

  it('refuses a non-member by the membership check first: no model check refusal, no count', async () => {
    const h = harness([]);
    const tried = triedModels(h);
    checked(h, Object.fromEntries(EVERY_CHAT_MODEL.map((model) => [model, false])));
    const store: SessionStore = {
      load: () => Promise.resolve(null), cancelRequested: () => Promise.resolve(false), put: () => Promise.resolve('written'),
    };
    const event = lambdaEvent(runBody());
    event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': FIXTURE_WS };
    const { emitter, events } = recordingEmitter();
    await runAssistant(parseLambdaEvent(event), emitter,
      { ...h.deps, sessions: { store, nowMs: () => 0, membership: membershipOf() } });
    const error = events.find((e) => e.type === EventType.RUN_ERROR);
    expect([tried, error === undefined, error && Reflect.get(error, 'code') === 'model_unavailable', counts()])
      .toStrictEqual([[], false, false, []]);
  });

  it('walks only the usable models when the passing ones cannot serve', async () => {
    const h = harness([]);
    const tried = triedModels(h, [SONNET55]);
    checked(h, { [SONNET5]: false, [SONNET46]: false });
    await run(runBody(), h);
    expect(tried).toStrictEqual([SONNET55, HAIKU55]);
  });

  it('runs every model as before with no check (the walk the capacity fallback\'s own)', async () => {
    const h = harness([]);
    const tried = triedModels(h, [SONNET55]);
    checked(h, undefined);
    await run(runBody(), h);
    expect([tried, counts()]).toStrictEqual([[SONNET55, SONNET5], []]);
  });
});
