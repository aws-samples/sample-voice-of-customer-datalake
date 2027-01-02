import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const FLAG = '--disable-wasm-trap-handler';
const underStryker = (): boolean => process.env.STRYKER_MUTATOR_WORKER !== undefined;

/** This package's root, from this file (src/), not process.cwd(), so the spec passes from any working directory. */
const ROOT = join(import.meta.dirname, '..');

/** The execArgv this package's vitest.config.ts gives with `env`, read by a node of its own (type stripping). */
function configExecArgv(env: NodeJS.ProcessEnv): unknown {
  const code = "const c = (await import('./vitest.config.ts')).default; console.log(JSON.stringify(c.test.execArgv))";
  const out = execFileSync(process.execPath, ['--input-type=module', '-e', code], { cwd: ROOT, env, encoding: 'utf8', timeout: 60_000 });
  return JSON.parse(out.trim().split('\n').at(-1) ?? 'null');
}

// Pins vitest.config.ts's worker flag; the reason is in the frontend's vitest.config.ts.
describe('the vitest worker', () => {
  it("runs with V8's WebAssembly trap handler off (--disable-wasm-trap-handler, vitest.config.ts)", () => {
    expect(process.execArgv.includes(FLAG)).toBe(!underStryker());
  });

  it('passes no worker flag under Stryker, whose threads pool refuses it (ERR_WORKER_INVALID_EXEC_ARGV)', () => {
    expect(configExecArgv({ ...process.env, STRYKER_MUTATOR_WORKER: '1' })).toStrictEqual([]);
  });
});
