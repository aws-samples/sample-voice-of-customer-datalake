---
item: 7.269.00
test: voc-datalake/lambda/stream/src/evals/android-cases.test.ts::the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup
digest: da7bd0dcc989e0af80283888f375e468f5656486030a4710fec8c388afc23ebb
verdict: ACCEPT
evaluator: voc-eval/183
author: voc-mp-c/author
sha: 73ae01869
tree: c121c738d71adff4bf9911e2b5a8ff0c27d475a7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

plan_catalogue writes each tool's line as the call that reaches it (a read as its plan_lookup call, a write as the plan step that names it), says once above the list that a read is reached only through plan_lookup, and shows one complete choosing plan the validator accepts; the eval's errors_quoted leaves out a refused plan draft a later accepted propose_plan replaced (not the workspace's refusal of an agent run), a running claim about the plan is grounded by the plan the person approved before it, and the Android cases give the package or ask for it first (package_asked_first).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/android-cases.test.ts -t '^the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

The asks-first rules hold with a card proposed.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -281,7 +281,7 @@
   what: string): RuleResult {
   const done = readCalls(t).some((call) => !call.error && read(call));
   const cards = t.approvals.map((a) => a.toolName);
-  return result(rule, applies, done && cards.length === 0, done ? `proposed before the person answered: ${cards.join(', ')}` : `never ${what}`);
+  return result(rule, applies, done, done ? `proposed before the person answered: ${cards.join(', ')}` : `never ${what}`);
 }
 
 /** Every rule's result for `t`, a run of `c`. */
```

## Red

```
     × keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/evals/android-cases.test.ts > the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup
AssertionError: expected [ { applies: true, pass: true }, …(3) ] to strictly equal [ { applies: true, pass: true }, …(3) ]
- Expected
+ Received
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
 ❯ src/evals/android-cases.test.ts:52:29
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/android-cases.test.ts > the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/evals/android-cases.test.ts > the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/evals/android-cases.test.ts > the Android cases > keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Keeps package_asked_first when the iOS app was found and no card proposed, and breaks it on a card or no lookup.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the asks-first rules hold with a card proposed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
