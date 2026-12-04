---
item: 7.269.00
test: voc-datalake/lambda/stream/src/evals/android-cases.test.ts::the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/android-cases.test.ts -t '^the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 73ae01869, the carry's base.

## Break

owner-two-apps does not expect the package question first.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/cases.json b/voc-datalake/lambda/stream/src/evals/cases.json
--- a/voc-datalake/lambda/stream/src/evals/cases.json
+++ b/voc-datalake/lambda/stream/src/evals/cases.json
@@ -549,7 +549,7 @@
       "artifacts": [],
       "quotes": 0,
       "existing": false,
-      "packageFirst": true
+      "packageFirst": false
     },
     "recorded": [
       {
```

## Red

```
stdout | src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card
stdout | src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card
stdout | src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card
     × has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card 18ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card
AssertionError: expected { first: false, plan: false, …(2) } to strictly equal { first: true, plan: false, …(2) }
- Expected
+ Received
-   "first": true,
+   "first": false,
 ❯ src/evals/android-cases.test.ts:47:8
```

The failure is the test's own expectation, shown above.

## Green

After `cases.json` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/evals/android-cases.test.ts > the Android cases > has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card 14ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Has owner-two-apps ask for the package first: no plan expected, and its recording finds the iOS app and proposes no card.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`) and plan validator, the eval rubric, case loader and cases over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (owner-two-apps does not expect the package question first), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
