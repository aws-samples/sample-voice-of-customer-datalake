/**
 * The flows' eval cases (templates/orchestration/evals/<flow>/cases/<case>/, lambda/engineering/benchmark/cases.py),
 * read at synth: the benchmark's are the voc-bench/1 ones, and the coach names one as the case its version should gain on.
 * (Out of engineering-runtime.ts, 7.615.00: its own concern, read from disk at synth.)
 */
import * as fs from 'fs';
import * as path from 'path';

const EVALS_DIR = path.join(__dirname, '../../templates/orchestration/evals');

/** The benchmark's case ids (the voc-bench/1 cases' directories' names, across the flows), sorted. */
export function benchmarkCaseIds(dir: string = EVALS_DIR): string[] {
  const cases = (flow: string): string => path.join(dir, flow, 'cases');
  return fs.readdirSync(dir).filter((flow) => fs.existsSync(cases(flow))).flatMap((flow) => fs.readdirSync(cases(flow))
    .filter((id) => /"schema": *"voc-bench\/1"/.test(fs.readFileSync(path.join(cases(flow), id, 'case.json'), 'utf8'))))
    .sort((a, b) => a.localeCompare(b, 'en'));
}
