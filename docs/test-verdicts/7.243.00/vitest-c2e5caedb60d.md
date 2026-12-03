---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the account > lets a case's own route win over the account's
digest: 971722d7260122987579de5d81ed7a898b0ed688451c6b3179ff74569faf2495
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the account > lets a case'"'"'s own route win over the account'"'"'s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

The account's answer wins over a case's own route.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/runner.ts b/voc-datalake/lambda/stream/src/evals/runner.ts
--- a/voc-datalake/lambda/stream/src/evals/runner.ts
+++ b/voc-datalake/lambda/stream/src/evals/runner.ts
@@ -250,7 +250,7 @@
   const deps = fakeDeps(routes, {
     invoke: (call) => {
       const key = `${call.method} ${call.path}`;
-      const answer = key in routes ? { answer: routes[key] } : accountAnswer(account, call);
+      const answer = accountAnswer(account, call) ?? (key in routes ? { answer: routes[key] } : undefined);
       if (answer === undefined) {
         harnessErrors.push(key);
         return Promise.reject(new ServiceError(`unfaked route ${key}`));
```

## Red

```
     × lets a case's own route win over the account's 33ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the account > lets a case's own route win over the account's
AssertionError: expected { projects: [] } to strictly equal { projects: [ { …(2) } ] }
- Expected
+ Received
-   "projects": [
-     {
-       "name": "Kettle",
-       "project_id": "p1",
-     },
-   ],
+   "projects": [],
 ❯ src/evals/account.test.ts:243:121
```

The failure is the test's own expectation, shown above.

## Green

After `runner.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the account > lets a case's own route win over the account's 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > lets a case's own route win over the account's 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > lets a case's own route win over the account's 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Lets a case's own route win over the account's.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the account's answer wins over a case's own route), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
