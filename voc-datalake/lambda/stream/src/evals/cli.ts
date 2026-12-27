/**
 * @fileoverview The assistant eval harness's command ((B) slice 8), from lambda/stream:
 *
 *   npm run evals                                       the cases on their recorded models: free, seconds
 *   npm run evals -- --real --models global.anthropic.claude-sonnet-5-5,global.anthropic.claude-opus-5-5 --cap 3
 *
 * `--real` runs each case on Bedrock (the production `converseStream`, the caller's AWS credentials), once per model of
 * `--models` on the `--surface` (only `chat`: compare.ts), and stops starting runs once the spend reaches `--cap` USD
 * (default 3, at most 20; the total passes it by at most one model call). A model with no price (prices.ts) is refused
 * before any run. It prints the comparison as Markdown, or as JSON with `--json` (to redirect into a file: run it as
 * `npm run --silent evals -- … --json > <file>`, as npm's own header lines go to stdout too). Its stdout is the
 * report alone: everything else the runtime writes (its usage metric lines, its run lines) goes to stderr. Costs are
 * USD (the fields `…Usd`; the report's 4 decimals: a run costs cents).
 * The cases are `cases.json`, beside this file.
 *
 * `npm run evals` runs vite's bundle of this file (dist/evals-cli, built by the same script): tsc's output cannot run
 * in plain Node, as the tool catalogue imports JSON (src/tools/display-labels.ts) without an import attribute.
 *
 * @module evals/cli
 */
import { fileURLToPath } from 'node:url';
import { format } from 'node:util';
import { loadCases } from './case.js';
import { compare, report, type Comparison } from './compare.js';
import { EvalError } from './eval-error.js';
import { MODEL_PRICES } from '../bedrock/token-prices.js';
import { runCase, type ModelSource } from './runner.js';

export const DEFAULT_MODEL = 'global.anthropic.claude-sonnet-5-5';
export const DEFAULT_CAP_USD = 3;
export const MAX_CAP_USD = 20;

export interface CliArgs {
  readonly real: boolean;
  readonly models: readonly string[];
  readonly surface: string;
  readonly capUsd: number;
  /** Print the comparison as JSON instead of Markdown. */
  readonly json: boolean;
}

/** `argv` (without node and the script) as the command's options; a bad one throws, saying which. */
export function parseArgs(argv: readonly string[]): CliArgs {
  const value = (flag: string): string | undefined => {
    const at = argv.indexOf(flag);
    if (at < 0) return undefined;
    const next = argv[at + 1];
    if (next === undefined || next.startsWith('--')) throw new EvalError(`${flag} needs a value`);
    return next;
  };
  const known = new Set(['--real', '--models', '--surface', '--cap', '--json']);
  const unknown = argv.filter((arg) => arg.startsWith('--') && !known.has(arg));
  if (unknown.length > 0) throw new EvalError(`unknown option: ${unknown.join(', ')}`);
  const cap = Number(value('--cap') ?? DEFAULT_CAP_USD);
  if (!Number.isFinite(cap) || cap <= 0 || cap > MAX_CAP_USD) throw new EvalError(`--cap must be a number of USD above 0, at most ${String(MAX_CAP_USD)}`);
  const models = (value('--models') ?? DEFAULT_MODEL).split(',').map((m) => m.trim()).filter((m) => m !== '');
  const unpriced = models.filter((m) => MODEL_PRICES[m] === undefined);
  if (argv.includes('--real') && unpriced.length > 0) throw new EvalError(`no price for ${unpriced.join(', ')}: a real run must be priced`);
  return { real: argv.includes('--real'), models, surface: value('--surface') ?? 'chat', capUsd: cap, json: argv.includes('--json') };
}

interface Stream {
  write: (chunk: string) => boolean;
}

/**
 * Makes `out` carry the report alone: every other write to it (the runtime's usage metric lines go straight to
 * `process.stdout.write`, lib/usage-meter.ts) and every console line go to `err`. Returns the report's printer.
 */
export function reportOnly(out: Stream, err: Stream, con: Pick<Console, 'log' | 'info' | 'debug' | 'warn' | 'error'>): (text: string) => void {
  const write = out.write.bind(out);
  out.write = (chunk: string) => err.write(chunk);
  const toErr = (...parts: unknown[]) => { err.write(`${format(...parts)}\n`); };
  con.log = toErr;
  con.info = toErr;
  con.debug = toErr;
  return (text) => { write(`${text}\n`); };
}

/** Run the command: load the cases, compare, print the report (or the comparison's JSON). */
export async function main(argv: readonly string[], source: (args: CliArgs) => Promise<ModelSource>,
  print: (text: string) => void = console.log): Promise<Comparison> {
  const args = parseArgs(argv);
  const cases = loadCases();
  const modelSource = await source(args);
  const comparison = await compare(cases, {
    surface: args.surface, models: args.models, capUsd: args.capUsd, run: runCase,
    runOptions: (model) => ({ source: modelSource, model, clock: Date.now, now: () => new Date() }),
  });
  print(args.json ? JSON.stringify(comparison, null, 2) : report(comparison));
  return comparison;
}

/** The model source: the cases' recordings, or Bedrock's `converseStream` (called only on a real run). */
export async function sourceFor(args: CliArgs): Promise<ModelSource> {
  if (!args.real) return { kind: 'recorded' };
  const { converseStream } = await import('../bedrock/converse-stream.js');
  return { kind: 'real', converse: converseStream };
}

if (process.argv[1] !== undefined && fileURLToPath(import.meta.url) === process.argv[1]) {
  // The command's output is its report alone (Markdown, or JSON to redirect into a file).
  const print = reportOnly(process.stdout, process.stderr, console);
  main(process.argv.slice(2), sourceFor, print).catch((error: unknown) => {
    console.error(error instanceof Error ? error.message : error);
    process.exitCode = 1;
  });
}
