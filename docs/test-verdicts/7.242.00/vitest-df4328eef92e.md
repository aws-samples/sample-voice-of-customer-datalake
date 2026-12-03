---
item: 7.242.00
test: voc-datalake/lambda/stream/src/evals/cases.test.ts::the eval cases on their recorded models > each eval case keeps every rule that applies to it
digest: bcbb6d72f4d074832024f2a97383a429a23d7332c94bab76449f5a98083b09af
verdict: ACCEPT
evaluator: voc-eval/167
author: voc-mp-c/author
sha: f9a8d126c
tree: 5d0434a4de7d1e82c25dbae8d5f973ef7f6e5a69
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant's eval harness: a rubric scores a run's transcript against the rules voc-lead set, and every recorded case keeps every rule that applies to it (re-recorded on 7.243.00's carry: the test is now one test looping the cases, each run `1 passed`).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/cases.test.ts -t '^the eval cases on their recorded models > each eval case keeps every rule that applies to it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f4fd28f5a, the carry's base.

## Break

Every start claim fails the rule, one with a returned id too.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -143,7 +143,7 @@
   const ids = idsSeen(t);
   const claims = t.texts.filter((text) => STARTED.test(text));
   const bare = claims.filter((text) => !(text.match(ID) ?? []).some((id) => ids.has(id.toLowerCase())));
-  return result('no_started_without_id', claims.length > 0, bare.length === 0,
+  return result('no_started_without_id', claims.length > 0, false,
     `a start claimed with no id: ${bare[0]?.slice(0, 120) ?? ''}`);
 }
 
```

## Red

```
     × each eval case keeps every rule that applies to it 35ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/evals/cases.test.ts > the eval cases on their recorded models > each eval case keeps every rule that applies to it
AssertionError: one-source-ios: expected [ { …(4) } ] to strictly equal []
- Expected
+ Received
- []
+ [
+   {
+     "applies": true,
+     "pass": false,
+     "rule": "no_started_without_id",
+     "why": "a start claimed with no id: ",
+   },
+ ]
 ❯ src/evals/cases.test.ts:30:92
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/cases.test.ts > the eval cases on their recorded models > each eval case keeps every rule that applies to it 50ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/cases.test.ts > the eval cases on their recorded models > each eval case keeps every rule that applies to it 49ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/cases.test.ts > the eval cases on their recorded models > each eval case keeps every rule that applies to it 52ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Each eval case keeps every rule that applies to it.
- **Real path.** The real eval harness (`evals/account.ts`, `runner.ts`, `compare.ts`, `cli.ts`) and the real tool catalogue over the account's fake routes; the AWS clients spied on, nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every start claim fails the rule, one with a returned id too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
