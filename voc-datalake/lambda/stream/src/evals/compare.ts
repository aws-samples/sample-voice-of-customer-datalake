/**
 * @fileoverview The model comparison of the assistant eval harness ((B) slice 8): every case run once per model of
 * one surface, each model's rubric pass rate, cost per run and latency, with a dollar cap: each run may spend only
 * what is left of it (the runner refuses a model call once that is spent, so the total passes the cap by at most the
 * one call that crossed it), and no run starts once it is reached.
 *
 * The harness drives the assistant's own loop, so the surface it swaps live is `chat` (the chat and the planner, one
 * model). The other surfaces run in jobs and plan steps the harness answers from fixtures (`agent_worker`, `documents`,
 * `enrichment`, `memory`): a comparison of one of those is refused here, saying so, rather than measured wrongly.
 *
 * @module evals/compare
 */
import type { EvalCase } from './case.js';
import { EvalError } from './eval-error.js';
import { costOf } from './prices.js';
import { ADVISORY_RULES, passRate, score, type RuleResult } from './rubric.js';
import type { RunOptions, ToolCall, Transcript } from './runner.js';

const SURFACES_IN_HARNESS: ReadonlySet<string> = new Set(['chat']);

interface CaseResult {
  readonly caseId: string;
  readonly model: string;
  readonly passRate: number;
  readonly costUsd: number;
  readonly latencyMs: number;
  readonly failed: readonly RuleResult[];
  /** The advisory rules' verdicts on the run (each that applies, passed or not): reported, not in the pass rate. */
  readonly advisory: readonly RuleResult[];
  /** What the run answered (its texts and tool calls), so an advisory verdict can be judged against it by hand: a
   *  false positive needs the answer's words, a false negative a run the rule passed or did not apply to. */
  readonly answer: { readonly texts: readonly string[]; readonly toolCalls: readonly ToolCall[] };
}

interface ModelRow {
  readonly model: string;
  readonly runs: number;
  readonly passRate: number;
  readonly costPerRunUsd: number;
  readonly latencyMs: number;
}

export interface Comparison {
  readonly surface: string;
  readonly results: readonly CaseResult[];
  readonly rows: readonly ModelRow[];
  readonly spentUsd: number;
  /** The runs not started because the spend reached the cap (`case@model`). */
  readonly skipped: readonly string[];
}

export interface CompareOptions {
  readonly surface: string;
  readonly models: readonly string[];
  readonly capUsd: number;
  readonly runOptions: (model: string) => RunOptions;
  readonly run: (evalCase: EvalCase, options: RunOptions) => Promise<Transcript>;
}

const mean = (values: readonly number[]) => (values.length === 0 ? 0 : values.reduce((a, b) => a + b, 0) / values.length);

function rowsOf(results: readonly CaseResult[], models: readonly string[]): ModelRow[] {
  return models.map((model) => {
    const mine = results.filter((r) => r.model === model);
    return { model, runs: mine.length, passRate: mean(mine.map((r) => r.passRate)), costPerRunUsd: mean(mine.map((r) => r.costUsd)),
      latencyMs: mean(mine.map((r) => r.latencyMs)) };
  });
}

/** Every case once per model (in that order), scored, until the spend reaches `capUsd`. */
export async function compare(cases: readonly EvalCase[], options: CompareOptions): Promise<Comparison> {
  if (!SURFACES_IN_HARNESS.has(options.surface)) {
    throw new EvalError(`the surface ${options.surface} runs in a job or a plan step, which this harness answers from fixtures: `
      + 'only chat can be compared here');
  }
  const results: CaseResult[] = [];
  const skipped: string[] = [];
  const spend = { usd: 0 };
  for (const model of options.models) {
    for (const evalCase of cases) {
      if (spend.usd >= options.capUsd) {
        skipped.push(`${evalCase.id}@${model}`);
        continue;
      }
      // The run may spend only what is left of the cap (it stops before a model call once that is spent).
      const transcript = await options.run(evalCase, { ...options.runOptions(model), budgetUsd: options.capUsd - spend.usd })
        .catch((error: unknown) => {
          // A run that cannot be scored (a harness error) stops the comparison: say where, and what was spent before it.
          // Anything else is a bug and goes on as it is (its type and stack).
          if (!(error instanceof EvalError)) throw error;
          throw new EvalError(`${evalCase.id}@${model}: ${error.message} (the comparison spent ${spend.usd.toFixed(4)} USD on `
            + `${String(results.length)} scored run(s) before it)`, { cause: error });
        });
      const rules = score(transcript, evalCase);
      const cost = costOf(transcript.usage);
      spend.usd += cost;
      results.push({ caseId: evalCase.id, model, passRate: passRate(rules), costUsd: cost, latencyMs: transcript.latencyMs,
        failed: rules.filter((r) => r.applies && !r.pass && !ADVISORY_RULES.has(r.rule)),
        advisory: rules.filter((r) => r.applies && ADVISORY_RULES.has(r.rule)),
        answer: { texts: transcript.texts, toolCalls: transcript.toolCalls } });
    }
  }
  return { surface: options.surface, results, rows: rowsOf(results, options.models), spentUsd: spend.usd, skipped };
}

/** The comparison as a Markdown report (one row per model, then each failed rule by case, then the advisory rules'
 *  verdicts apart). */
export function report(comparison: Comparison): string {
  const lines = [
    `# Assistant evals: surface ${comparison.surface}`, '',
    'Only the chat surface (the chat and the planner) is measured here: the jobs and plan steps are answered from '
      + 'fixtures, so their models are not compared.', '',
    '| Model | Runs | Pass rate | Cost per run (USD) | Latency (ms) |', '|---|---|---|---|---|',
    ...comparison.rows.map((row) => `| ${row.model} | ${String(row.runs)} | ${(row.passRate * 100).toFixed(1)} % `
      + `| ${row.costPerRunUsd.toFixed(4)} | ${row.latencyMs.toFixed(0)} |`),
    '', `Spent: ${comparison.spentUsd.toFixed(4)} USD.`,
  ];
  if (comparison.skipped.length > 0) lines.push(`Not run (the cap): ${comparison.skipped.join(', ')}.`);
  const failures = comparison.results.flatMap((r) => r.failed.map((f) => `- ${r.caseId} @ ${r.model}: ${f.rule}: ${f.why}`));
  if (failures.length > 0) lines.push('', '## Failed rules', '', ...failures);
  const advisory = comparison.results.flatMap((r) => r.advisory.map((a) => `- ${r.caseId} @ ${r.model}: ${a.rule}: `
    + `${a.pass ? 'pass' : 'fail'}: ${a.why}`));
  if (advisory.length > 0) lines.push('', '## Advisory rules (reported, not in the pass rate)', '', ...advisory);
  return lines.join('\n');
}
