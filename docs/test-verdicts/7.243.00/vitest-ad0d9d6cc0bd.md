---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/cli-output.test.ts::reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout
digest: 8ee847556b9a6f1395353fa6246efdfc01cbcedf54cc2ef5ded5e8d7fce21bb9
verdict: ACCEPT
evaluator: voc-eval/158
author: voc-mp-c/author
sha: 3d986600e
tree: cc513ce5cfb93fe7455719f43b622c70db514af7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A real-model run of the assistant eval harness reaches no backend but the model: every route a tool can reach is answered by an account (a quiet deployment, a case's reviews its feedback, a store that finds the app asked for) under each case's own routes; a route neither fakes, or a tool's own model call, stops the case as a harness error with no more model calls, never scored; a comparison names case@model and the spend; a run sends the browser's 14-day window; --json prints only the JSON on stdout.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/cli-output.test.ts -t '^reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

Other writes to stdout stay on stdout.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/cli.ts b/voc-datalake/lambda/stream/src/evals/cli.ts
--- a/voc-datalake/lambda/stream/src/evals/cli.ts
+++ b/voc-datalake/lambda/stream/src/evals/cli.ts
@@ -69,7 +69,6 @@
  */
 export function reportOnly(out: Stream, err: Stream, con: Pick<Console, 'log' | 'info' | 'debug' | 'warn' | 'error'>): (text: string) => void {
   const write = out.write.bind(out);
-  out.write = (chunk: string) => err.write(chunk);
   const toErr = (...parts: unknown[]) => { err.write(`${format(...parts)}\n`); };
   con.log = toErr;
   con.info = toErr;
```

## Red

```
     × sends every other stdout write and console line to stderr, and the report alone to stdout 16ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/evals/cli-output.test.ts > reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout
AssertionError: expected { out: [ …(2) ], err: [ …(3) ] } to strictly equal { …(2) }
- Expected
+ Received
-     "{\"_aws\":{\"CloudWatchMetrics\":[]}}
- ",
+     "{\"_aws\":{\"CloudWatchMetrics\":[]}}
+ ",
 ❯ src/evals/cli-output.test.ts:25:50
```

The failure is the test's own expectation, shown above.

## Green

After `cli.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/cli-output.test.ts > reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/evals/cli-output.test.ts > reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/evals/cli-output.test.ts > reportOnly > sends every other stdout write and console line to stderr, and the report alone to stdout 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Sends every other stdout write and console line to stderr, and the report alone to stdout.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (other writes to stdout stay on stdout), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
