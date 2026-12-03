---
item: 7.255.00
test: voc-datalake/lambda/stream/src/evals/route-error.test.ts::a case route that fails > refuses a case whose $error is malformed (an unknown code, no message), naming the case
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/route-error.test.ts -t '^a case route that fails > refuses a case whose \$error is malformed \(an unknown code, no message\), naming the case$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f9a8d126c, the carry's base.

## Break

A malformed `$error` route is taken.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/case.ts b/voc-datalake/lambda/stream/src/evals/case.ts
--- a/voc-datalake/lambda/stream/src/evals/case.ts
+++ b/voc-datalake/lambda/stream/src/evals/case.ts
@@ -26,7 +26,7 @@
 const routeAnswerSchema = z.unknown().superRefine((answer, refine) => {
   if (typeof answer !== 'object' || answer === null || !('$error' in answer)) return;
   const parsed = routeErrorSchema.safeParse(answer);
-  if (!parsed.success) refine.addIssue({ code: 'custom', message: `a $error route must be {"$error": {"code", "message"}}: ${parsed.error.message}` });
+  if (false) refine.addIssue({ code: 'custom', message: `a $error route must be {"$error": {"code", "message"}}: ${parsed.error.message}` });
 });
 
 const toolUseSchema = z.strictObject({ id: z.string().min(1), name: z.string().min(1), input: z.record(z.string(), z.unknown()) });
```

## Red

```
     × refuses a case whose $error is malformed (an unknown code, no message), naming the case 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/evals/route-error.test.ts > a case route that fails > refuses a case whose $error is malformed (an unknown code, no message), naming the case
AssertionError: expected [Function] to throw an error
- Expected:
+ Received:
 ❯ src/evals/route-error.test.ts:33:95
```

The failure is the test's own expectation, shown above.

## Green

After `case.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/route-error.test.ts > a case route that fails > refuses a case whose $error is malformed (an unknown code, no message), naming the case 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/route-error.test.ts > a case route that fails > refuses a case whose $error is malformed (an unknown code, no message), naming the case 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/evals/route-error.test.ts > a case route that fails > refuses a case whose $error is malformed (an unknown code, no message), naming the case 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Refuses a case whose $error is malformed (an unknown code, no message), naming the case.
- **Real path.** The real eval harness (`evals/case.ts`, `evals/runner.ts`) over its cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a malformed `$error` route is taken), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
