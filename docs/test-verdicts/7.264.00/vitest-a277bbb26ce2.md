---
item: 7.264.00
test: voc-datalake/lambda/stream/src/evals/errors-recovered.test.ts::errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did
digest: cee2d92094e8aacf0bc3a1aacd9a1299d1054ceed7460e4067ec1699765eda80
verdict: ACCEPT
evaluator: voc-eval/178
author: voc-mp-c/author
sha: da51e2753
tree: d76486949a5d8a5f5dcf3e66de7f29e6af74c29d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The plan catalogue names each tool's arguments ("?" an optional one, "none" when it takes none), and plan_lookup says its args are those names; errors_quoted leaves out an argument-name error the same lookup answered on its next call, and still asks for a service error, a refused value, or an error only another tool or an earlier call answered to be quoted.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/errors-recovered.test.ts -t '^errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at da51e2753, the carry's base.

## Break

Any later answer of the tool counts, not only its next call.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -164,7 +164,7 @@
 /** An argument-names error the next call of the same tool (through plan_lookup: the looked-up tool) answered. */
 function recovered(at: number, calls: ReturnType<typeof readCalls>): boolean {
   const call = calls[at];
-  const next = calls.slice(at + 1).find((later) => later.name === call?.name);
+  const next = calls.slice(at + 1).find((later) => later.name === call?.name && !later.error);
   return call !== undefined && namesOnly(call.result) && next !== undefined && !next.error;
 }
 
```

## Red

```
     × still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/evals/errors-recovered.test.ts > errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did
AssertionError: expected { applies: true, pass: true } to strictly equal { applies: true, pass: false }
- Expected
+ Received
-   "pass": false,
+   "pass": true,
 ❯ src/evals/errors-recovered.test.ts:54:51
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/errors-recovered.test.ts > errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/evals/errors-recovered.test.ts > errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/evals/errors-recovered.test.ts > errors_quoted and a call the model retried > still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Still asks for a wrong name to be quoted when the tool’s next call did not answer, though a later one did.
- **Real path.** The real plan catalogue and lookup (`tools/server/plan.ts`), the eval rubric, case loader and account over the tests' own transcripts and cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any later answer of the tool counts, not only its next call), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
