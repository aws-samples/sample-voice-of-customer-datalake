---
item: 7.613.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00)
digest: e09403b092a2c867c868acd3a94ef37e8802fc08af85c462fffc44a88ab95210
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^ErasurePanel once moved > offers default'"'"'s sources though it has no profile, and starts an erasure by source id with one \(7\.613\.00\)$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 carry 1745a8fdfcb99795c833856f5bb036d979acc1d7 (tree 091c182f), the gate's own pinned command. The author's tree was not edited.

## Break

The listed sources dropped from "Within source": the profiles only. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/ErasurePanel.tsx
@@ -137,1 +137,1 @@
-    return [...profiled, ...listed.filter((id) => !profiled.includes(id))]
+    return [...profiled]
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (20 tests | 1 failed | 19 skipped) 5107ms
   ❯ ErasurePanel once moved (6)
     × offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 5106ms
 Test Files  1 failed (1)
      Tests  1 failed | 19 skipped (20)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00)
AssertionError: expected [ '' ] to strictly equal [ '', 'web_reviews_example' ]
- Expected
+ Received
-   "web_reviews_example",
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:302:10
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 329ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 337ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > ErasurePanel once moved > offers default's sources though it has no profile, and starts an erasure by source id with one (7.613.00) 336ms
 Test Files  1 passed (1)
      Tests  1 passed | 19 skipped (20)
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
