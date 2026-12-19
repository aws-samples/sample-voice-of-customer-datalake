---
item: 7.616.00
test: voc-datalake/lib/stacks/core-aggregates-counters-index.test.ts::voc-aggregates, the workspace counters index (7.616.00) > is keys only, on ws_counter and pk, on the table the metric-type index is on
digest: ffd1fee367a42bc84c8fb2d5c0015ccf2793904b7b2148fbf57ae57ef006f369
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/core-aggregates-counters-index.test.ts -t '^voc-aggregates, the workspace counters index \(7\.616\.00\) > is keys only, on ws_counter and pk, on the table the metric-type index is on$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (e25cf6149 with 7.616.00 applied, unstaged) at e25cf614918ad899bc071cee3ad20432c762d71a (tree c3c8540f), the gate's own pinned command. The author's tree was not edited.

## Break

The workspaces' counters index projects every attribute. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/core-stack.ts
+++ b/voc-datalake/lib/stacks/core-stack.ts
@@ -320,1 +320,1 @@
-      projectionType: dynamodb.ProjectionType.KEYS_ONLY,
+      projectionType: dynamodb.ProjectionType.ALL,  // voc-eval2 break
```

## Red

```
 ❯ lib/stacks/core-aggregates-counters-index.test.ts (1 test | 1 failed) 6ms
   ❯ voc-aggregates, the workspace counters index (7.616.00) (1)
     × is keys only, on ws_counter and pk, on the table the metric-type index is on 5ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/stacks/core-aggregates-counters-index.test.ts > voc-aggregates, the workspace counters index (7.616.00) > is keys only, on ws_counter and pk, on the table the metric-type index is on
AssertionError: expected { …(3) } to strictly equal { …(3) }
- Expected
+ Received
-     "ProjectionType": "KEYS_ONLY",
+     "ProjectionType": "ALL",
 ❯ lib/stacks/core-aggregates-counters-index.test.ts:23:86
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/stacks/core-aggregates-counters-index.test.ts > voc-aggregates, the workspace counters index (7.616.00) > is keys only, on ws_counter and pk, on the table the metric-type index is on 1ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ lib/stacks/core-aggregates-counters-index.test.ts > voc-aggregates, the workspace counters index (7.616.00) > is keys only, on ws_counter and pk, on the table the metric-type index is on 15ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ lib/stacks/core-aggregates-counters-index.test.ts > voc-aggregates, the workspace counters index (7.616.00) > is keys only, on ws_counter and pk, on the table the metric-type index is on 2ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **tests_item**: the test pins one of 7.616.00 (Fable for the judgement seats; a workspace's every counter swept at its delete)'s rules, the one the break above breaks (the workspaces' counters index projects every attribute).
- **real_path**: it drives the product's own code (core-stack.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
