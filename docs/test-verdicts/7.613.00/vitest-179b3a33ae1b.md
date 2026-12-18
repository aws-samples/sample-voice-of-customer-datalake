---
item: 7.613.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00)
digest: 2d462f344d563ca190cd8ad761a7313f95b37a5e84ab1fc827e7b15bdb83f040
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^ErasurePanel once moved > offers default'"'"'s sources though it has no profile, and starts an erasure by source id with one \(7\.613\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 carry 1745a8fdfcb99795c833856f5bb036d979acc1d7 (tree 091c182f), the gate's own pinned command. The author's tree was not edited.

## Break

The listed sources dropped from "Within source": the profiles only. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -141,1 +141,1 @@
-    return [...profiled, ...listed.filter((id) => !profiled.includes(id))]
+    return [...profiled]
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (30 tests | 1 failed | 29 skipped) 5113ms
   ❯ ErasurePanel once moved (8)
     × offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 5112ms
 Test Files  1 failed (1)
      Tests  1 failed | 29 skipped (30)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00)
AssertionError: expected [ '' ] to strictly equal [ '', 'web_reviews_example' ]
- Expected
+ Received
-   "web_reviews_example",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:337:10
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 344ms
 Test Files  1 passed (1)
      Tests  1 passed | 29 skipped (30)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 337ms
 Test Files  1 passed (1)
      Tests  1 passed | 29 skipped (30)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 342ms
 Test Files  1 passed (1)
      Tests  1 passed | 29 skipped (30)
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the listed sources dropped from "Within source": the profiles only).
- **real_path**: it drives the product's own code (ErasurePanel.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its `toStrictEqual` of the picker's options receives only All sources where default's listed source is expected. The old profiles-only list, the panel reading `sources`, and `person_sources` not parsed each turn it red at the same line.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
