/**
 * The eval command: its options (the defaults, a bad cap, an unknown option, a flag with no value), a recorded run of
 * the cases printed as Markdown and as JSON, and the recorded source (a real one is only built with --real).
 */
import { describe, expect, it } from 'vitest';
import { silenceConsole } from '../assistant/runtime/__fixtures__/harness.js';
import { DEFAULT_CAP_USD, DEFAULT_MODEL, main, parseArgs, sourceFor } from './cli.js';

silenceConsole();

describe('parseArgs', () => {
  it('defaults to the recorded models, Sonnet on chat, a 3 USD cap', () => {
    expect(parseArgs([])).toStrictEqual({ real: false, models: [DEFAULT_MODEL], surface: 'chat', capUsd: DEFAULT_CAP_USD, json: false });
  });

  it('reads --real, --models, --surface, --cap and --json', () => {
    const models = 'global.anthropic.claude-sonnet-5-5, global.anthropic.claude-opus-5-5';
    expect(parseArgs(['--real', '--models', models, '--surface', 'chat', '--cap', '20', '--json']))
      .toStrictEqual({ real: true, models: ['global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-opus-5-5'],
        surface: 'chat', capUsd: 20, json: true });
    // Recorded, any name goes (nothing is priced).
    expect(parseArgs(['--models', 'a']).models).toStrictEqual(['a']);
  });

  it('refuses a cap above 20 USD, at or below 0, or not a number', () => {
    for (const cap of ['21', '0', 'lots']) expect(() => parseArgs(['--cap', cap])).toThrow('--cap must be');
  });

  it('refuses an unknown option, a flag with no value and an unpriced model on a real run', () => {
    expect(() => parseArgs(['--fast'])).toThrow('unknown option: --fast');
    expect(() => parseArgs(['--models'])).toThrow('--models needs a value');
    expect(() => parseArgs(['--cap', '--real'])).toThrow('--cap needs a value');
    expect(() => parseArgs(['--real', '--models', 'us.anthropic.some-model'])).toThrow('no price for us.anthropic.some-model');
  });

  it('has no --cases or --out: the cases are cases.json, the JSON goes to standard output with --json', () => {
    expect(() => parseArgs(['--cases', 'x'])).toThrow('unknown option: --cases');
    expect(() => parseArgs(['--out', 'x'])).toThrow('unknown option: --out');
  });
});

describe('main', () => {
  it('runs the cases on their recordings and prints the report', async () => {
    const printed: string[] = [];
    const comparison = await main([], sourceFor, (text) => printed.push(text));
    expect(comparison.rows).toStrictEqual([expect.objectContaining({ model: DEFAULT_MODEL, runs: 6, passRate: 1 })]);
    expect(printed).toHaveLength(1);
    expect(printed[0]).toContain('# Assistant evals: surface chat');
  });

  it('with --json, prints the comparison as JSON instead', async () => {
    const printed: string[] = [];
    const comparison = await main(['--json'], sourceFor, (text) => printed.push(text));
    expect(printed).toHaveLength(1);
    expect(JSON.parse(printed[0] ?? '')).toStrictEqual(JSON.parse(JSON.stringify(comparison)));
    expect(JSON.parse(printed[0] ?? '')).toMatchObject({ surface: 'chat', skipped: [] });
  });

  it('uses the recordings unless --real', async () => {
    await expect(sourceFor(parseArgs([]))).resolves.toStrictEqual({ kind: 'recorded' });
  });

  it('with --real, the production converseStream (loaded, never called here)', async () => {
    const { converseStream } = await import('../bedrock/converse-stream.js');
    await expect(sourceFor(parseArgs(['--real']))).resolves.toStrictEqual({ kind: 'real', converse: converseStream });
  });
});
