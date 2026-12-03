---
item: 7.265.00
test: voc-datalake/lambda/stream/src/evals/categories-first.test.ts::categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories
digest: 98ad9179bedf8c9430dc94a2c80c0be9c8cd198d87a29bd18f9db41fa60f0cf7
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

The eval's build cases have the categories a real setup has; one case with none expects the categories question first, pinned by the counted rule categories_first (it read the categories and proposed no card), which applies to that case alone and is refused on a case of more than one turn.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/categories-first.test.ts -t '^categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at da51e2753, the carry's base.

## Break

categories_first always holds.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -232,7 +232,7 @@
 function categoriesFirst(t: Transcript, c: EvalCase): RuleResult {
   const read = readCalls(t).some((call) => call.name === 'list_categories' && !call.error);
   const cards = t.approvals.map((a) => a.toolName);
-  return result('categories_first', c.expect.categoriesFirst === true, read && cards.length === 0,
+  return result('categories_first', c.expect.categoriesFirst === true, true,
     read ? `proposed before the person answered: ${cards.join(', ')}` : 'never read the categories');
 }
 
```

## Red

```
     × breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/evals/categories-first.test.ts > categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories
AssertionError: expected [ { applies: true, pass: true }, …(3) ] to strictly equal [ Array(4) ]
- Expected
+ Received
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
 ❯ src/evals/categories-first.test.ts:67:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/categories-first.test.ts > categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/evals/categories-first.test.ts > categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/evals/categories-first.test.ts > categories first in the eval > breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Breaks it on a save before the person answered, a plan, a source write, and a run that never read the categories.
- **Real path.** The real plan catalogue and lookup (`tools/server/plan.ts`), the eval rubric, case loader and account over the tests' own transcripts and cases; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (categories_first always holds), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
