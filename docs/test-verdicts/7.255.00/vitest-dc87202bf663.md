---
item: 7.255.00
test: voc-datalake/lambda/stream/src/evals/route-error.test.ts::a case route that fails > rejects with the AssistantToolError its $error names, as the backend does, and is no harness error
digest: 117096a4a86634dd40573c8199c7e87e03b322707d9cf1f5a0c4611ee6bb2967
verdict: ACCEPT
evaluator: voc-eval/167
author: voc-mp-c/author
sha: f9a8d126c
tree: 4fc53202d1a8788202090c33e5e398eb8eb71020
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The eval harness can make a case's lookup fail as the backend fails it (a route `{"$error": {code, message}}` rejects with that AssistantToolError, the model's to handle, no harness error; a malformed one is refused, naming the case), and a new case pins what a build request should do then: propose the one plan on its first turn, the error quoted.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/route-error.test.ts -t '^a case route that fails > rejects with the AssistantToolError its \$error names, as the backend does, and is no harness error$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f9a8d126c, the carry's base.

## Break

A case route's `$error` is answered as a value, not failed as the backend fails it.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/runner.ts b/voc-datalake/lambda/stream/src/evals/runner.ts
--- a/voc-datalake/lambda/stream/src/evals/runner.ts
+++ b/voc-datalake/lambda/stream/src/evals/runner.ts
@@ -258,7 +258,6 @@
       }
       // A case route that fails as the backend fails it (`$error`) is the model's to handle, like any refusal.
       const failure = routeErrorSchema.safeParse(answer.answer);
-      if (failure.success) return Promise.reject(new AssistantToolError(failure.data.$error.code, failure.data.$error.message));
       return answer.answer instanceof Error ? Promise.reject(answer.answer) : Promise.resolve(answer.answer);
     },
     converse: () => {
```

## Red

```
     × rejects with the AssistantToolError its $error names, as the backend does, and is no harness error 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/evals/route-error.test.ts > a case route that fails > rejects with the AssistantToolError its $error names, as the backend does, and is no harness error
AssertionError: expected { Object (failed, harnessErrors) } to strictly equal { …(2) }
- Expected
+ Received
-   "failed": AssistantToolError {
+   "failed": {
+     "$error": {
+       "code": "unavailable",
-     "statusCode": 502,
-     "name": "AssistantToolError",
-     "code": "unavailable",
-     "serverCode": undefined,
-     "automations": [],
+     },
 ❯ src/evals/route-error.test.ts:28:39
```

The failure is the test's own expectation, shown above.

## Green

After `runner.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/route-error.test.ts > a case route that fails > rejects with the AssistantToolError its $error names, as the backend does, and is no harness error 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/route-error.test.ts > a case route that fails > rejects with the AssistantToolError its $error names, as the backend does, and is no harness error 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/route-error.test.ts > a case route that fails > rejects with the AssistantToolError its $error names, as the backend does, and is no harness error 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Rejects with the AssistantToolError its $error names, as the backend does, and is no harness error.
- **Real path.** The real eval harness (`evals/case.ts`, `evals/runner.ts`) over its cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a case route's `$error` is answered as a value, not failed as the backend fails it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
