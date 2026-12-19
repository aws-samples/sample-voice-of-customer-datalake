---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the harness-error guard > leaves a case's own error route to the model: a tool error, not a harness error
digest: 42716053eecab2f61d37e960266ef00d3cd63ae817f127a2677cf74378956c77
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the harness-error guard > leaves a case'"'"'s own error route to the model: a tool error, not a harness error$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A case's own error route counts as a harness error.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/runner.ts b/voc-datalake/lambda/stream/src/evals/runner.ts
--- a/voc-datalake/lambda/stream/src/evals/runner.ts
+++ b/voc-datalake/lambda/stream/src/evals/runner.ts
@@ -268,6 +268,7 @@
       // A case route that fails as the backend fails it (`$error`) is the model's to handle, like any refusal.
       const failure = routeErrorSchema.safeParse(answer.answer);
       if (failure.success) return Promise.reject(new AssistantToolError(failure.data.$error.code, failure.data.$error.message));
+      if (answer.answer instanceof Error) harnessErrors.push(key); // voc-eval break
       return answer.answer instanceof Error ? Promise.reject(answer.answer) : Promise.resolve(answer.answer);
     },
     converse: () => {
```

## Red

```
     × leaves a case's own error route to the model: a tool error, not a harness error 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the harness-error guard > leaves a case's own error route to the model: a tool error, not a harness error
AssertionError: expected [ 'GET /projects' ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "GET /projects",
+ ]
 ❯ src/evals/account.test.ts:337:27
```

## Green

After `runner.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/evals/account.test.ts > the harness-error guard > leaves a case's own error route to the model: a tool error, not a harness error 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > leaves a case's own error route to the model: a tool error, not a harness error 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the harness-error guard > leaves a case's own error route to the model: a tool error, not a harness error 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Leaves a case's own error route to the model: a tool error, not a harness error.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a case's own error route counts as a harness error), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149 with 7.616.00 in the tree): the train moved this test's digest, and its earlier Break no longer places in today's file (a `$error` answer is now read before the Error one). The Break is the same rule written against today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
