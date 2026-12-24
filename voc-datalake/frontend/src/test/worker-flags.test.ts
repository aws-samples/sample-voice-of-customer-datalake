import { execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// Pins vitest.config.ts's worker flag; the reason is in its comment.
describe('the vitest worker', () => {
  it("runs with V8's WebAssembly trap handler off (--disable-wasm-trap-handler, vitest.config.ts)", () => {
    // Stryker's own runs (below) get none, and its initial test run runs this spec too.
    expect(process.execArgv.includes('--disable-wasm-trap-handler')).toBe(process.env.STRYKER_MUTATOR_WORKER === undefined)
  })

  it('passes no worker flag under Stryker, whose threads pool refuses it (ERR_WORKER_INVALID_EXEC_ARGV)', () => {
    // A node of its own loads the config (type stripping), with Stryker's variable set as its runner sets it.
    // The package's root from this file (src/test/), not process.cwd(), so the spec passes from any working directory.
    const root = join(import.meta.dirname, '..', '..')
    expect(existsSync(join(root, 'vitest.config.ts'))).toBe(true)
    const code = "const c = (await import('./vitest.config.ts')).default; console.log(JSON.stringify(c.test.execArgv))"
    const out = execFileSync(process.execPath, ['--input-type=module', '-e', code], {
      cwd: root,
      env: { ...process.env, STRYKER_MUTATOR_WORKER: '1' },
      encoding: 'utf8',
      timeout: 60_000,
    })
    expect(JSON.parse(out.trim().split('\n').at(-1) ?? 'null')).toStrictEqual([])
  })
})
