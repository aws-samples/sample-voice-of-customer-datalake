---
item: 7.215.00
change: exemption all no-behaviour bdc2da8b3c07
proposed_by: voc-lead-3h/wasmtrap
reviewer: voc-eval/118
sha: 67dc27ecc
tree: e8148fd5d5b7846989dd190299cfbf6f402e3f0f
---

## Reasons

Agreed. The change is the three suites' vitest.config.ts (workers start with --disable-wasm-trap-handler, none when
STRYKER_MUTATOR_WORKER is set) and their specs: test tooling, no product code. So there is no product behaviour for a
unit, e2e or regression test to pin, and every layer is honestly empty. The reason's digest is bdc2da8b3c07, and it
describes the change accurately.

I ran the six worker-flags specs on this code, in a scratch tree equal to the staged one:
- **The first spec** ("runs with V8's WebAssembly trap handler off") went red in each suite on the flag removed from
  its config (`execArgv: []`), at its `toBe(true)`, then green 3/3.
- **The CDK "passes no worker flag under Stryker" spec** went red on the flag made unconditional, at its
  `toStrictEqual([])`, then green 3/3.
- **The frontend and stream "under Stryker" specs** pass when run from their suite's folder, as validate.sh's
  vitest steps run them, but fail unbroken from the repository root. Both read ./vitest.config.ts from
  process.cwd(). Their pin holds in the gate's validate steps. Making them independent of the working directory is
  a follow-up for their author, as voc-lead noted.

The owner's three conditions are where the reason says. The specs are above. The CHANGELOG holds the 20 runs in a
row under load (a 1-minute load of 47 to 102) and names the cause: V8's WebAssembly trap handler, backed by the
600 clean runs with it off, saying plainly that why it faults is not known. Its new Tests line explains why the specs
are not registered.
