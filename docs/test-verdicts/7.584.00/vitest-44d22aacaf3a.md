---
item: 7.584.00
test: voc-datalake/frontend/src/workspaceTabs.lockstep.test.ts::the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason
digest: 5cf1fb855ac10f234aa5e7d1c9436b8512e2cdff31fc2affc9a315010e33c1f6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's workspace-bounds proof, its step 2: the every-tab walk.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspaceTabs.lockstep.test.ts -t '^the every-tab walk'"'"'s list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The not-found route (`*`) is left out of the walk with a blank reason. In the scratch tree:

```diff
--- a/voc-datalake/frontend/e2e/lib/workspaceTabs.json
+++ b/voc-datalake/frontend/e2e/lib/workspaceTabs.json
@@ -1,1 +1,1 @@
-      "why": "the not-found page"
+      "why": "  "
```

## Red

```
   → expected [ '*' ] to strictly equal []
 FAIL  src/workspaceTabs.lockstep.test.ts > the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason
AssertionError: expected [ '*' ] to strictly equal []
- Expected
+ Received
     48|     expect(unexplained).toStrictEqual([])
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/workspaceTabs.lockstep.test.ts > the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason 1ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ src/workspaceTabs.lockstep.test.ts > the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason 1ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

```
✓ src/workspaceTabs.lockstep.test.ts > the every-tab walk's list, held to the router > gives every route not walked its reason, and every tab the mock skips its reason 1ms
Test Files  1 passed (1)
Tests  1 passed | 4 skipped (5)
```

## Reasons

- **tests_item**: the test pins one of the every-tab walk's rules, the one the break above breaks (the not-found route (`*`) is left out of the walk with a blank reason.).
- **real_path**: it drives the product's own code (workspaceTabs.json) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `expect(unexplained).toStrictEqual([])` fails: it receives `['*']`.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
