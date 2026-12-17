---
item: 7.613.00
test: voc-datalake/frontend/src/api/sourceProfilesApi.test.ts::erasure jobs > reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00)
digest: c04f4953679a2e8afc7b415f1ae01bcd17822a42bebd360db9f0340c0ac773bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/sourceProfilesApi.test.ts -t '^erasure jobs > reads a person'"'"'s erasure sources on their own, valid ids only, none when absent \(7\.613\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 carry 1745a8fdfcb99795c833856f5bb036d979acc1d7 (tree 091c182f), the gate's own pinned command. The author's tree was not edited.

## Break

`person_sources` not parsed (the list given as none). In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/sourceProfilesApi.ts
+++ b/voc-datalake/frontend/src/api/sourceProfilesApi.ts
@@ -426,1 +426,1 @@
-    personSources: normalizePersonErasureSources(raw) }
+    personSources: [] }
```

## Red

```
 ❯ src/api/sourceProfilesApi.test.ts (16 tests | 1 failed | 15 skipped) 7ms
   ❯ erasure jobs (12)
     × reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00) 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/api/sourceProfilesApi.test.ts > erasure jobs > reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00)
AssertionError: expected [ [], [] ] to strictly equal [ [ 'web_x', 'manual_import' ], [] ]
- Expected
+ Received
-   [
-     "web_x",
-     "manual_import",
-   ],
+   [],
 ❯ src/api/sourceProfilesApi.test.ts:120:8
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/api/sourceProfilesApi.test.ts > erasure jobs > reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/api/sourceProfilesApi.test.ts > erasure jobs > reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/api/sourceProfilesApi.test.ts > erasure jobs > reads a person's erasure sources on their own, valid ids only, none when absent (7.613.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (`person_sources` not parsed (the list given as none)).
- **real_path**: it drives the product's own code (sourceProfilesApi.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` of the parsed lists receives `[[], []]` where the valid ids are expected.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
