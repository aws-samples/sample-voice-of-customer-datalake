---
item: 7.243.00
test: voc-datalake/lambda/stream/src/evals/account.test.ts::the account > has a store that finds the app it was asked for, and only an id its search gave (an Android package never)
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/account.test.ts -t '^the account > has a store that finds the app it was asked for, and only an id its search gave \(an Android package never\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 3d986600e, the carry's base.

## Break

A store lookup finds any id, not only one a search gave.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/account.ts b/voc-datalake/lambda/stream/src/evals/account.ts
--- a/voc-datalake/lambda/stream/src/evals/account.ts
+++ b/voc-datalake/lambda/stream/src/evals/account.ts
@@ -197,7 +197,7 @@
       return [{ id, name, developer: 'Example Apps', url: `https://apps.apple.com/app/id${id}` }];
     },
     lookup: (platform, id) => {
-      const name = platform === 'ios' ? names.get(id) : undefined;
+      const name = platform === 'ios' ? (names.get(id) ?? 'Example') : undefined;
       return name === undefined ? { status: 'missing' } : { status: 'found', app: { name, developer: 'Example Apps' } };
     },
   };
```

## Red

```
     × has a store that finds the app it was asked for, and only an id its search gave (an Android package never) 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/evals/account.test.ts > the account > has a store that finds the app it was asked for, and only an id its search gave (an Android package never)
AssertionError: expected [ { id: '6450000001', …(3) }, …(3) ] to strictly equal [ { id: '6450000001', …(3) }, …(3) ]
- Expected
+ Received
-     "status": "missing",
+     "app": {
+       "developer": "Example Apps",
+       "name": "Example",
+     },
+     "status": "found",
 ❯ src/evals/account.test.ts:227:68
```

The failure is the test's own expectation, shown above.

## Green

After `account.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/account.test.ts > the account > has a store that finds the app it was asked for, and only an id its search gave (an Android package never) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > has a store that finds the app it was asked for, and only an id its search gave (an Android package never) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/evals/account.test.ts > the account > has a store that finds the app it was asked for, and only an id its search gave (an Android package never) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Has a store that finds the app it was asked for, and only an id its search gave (an Android package never).
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a store lookup finds any id, not only one a search gave), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
