---
item: 7.613.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::a tab loaded before the move, once the deployment has moved (7.613.00) > never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it
digest: 65f6c5fdf8abd9a8a1da21c3cd57d634c74aca51a6f164b9e7531cd83ff4b993
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: fc2b52645d923349e0a3b9be8e022dd1a95a614f
tree: 16b65fbaad249265846f20a8538b88377f28854b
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^a tab loaded before the move, once the deployment has moved \(7\.613\.00\) > never sends a stale page'"'"'s whole-source erasure to default: it says why and shows default'"'"'s form, then sends it$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 tip fc2b52645d923349e0a3b9be8e022dd1a95a614f (tree 16b65fba), the gate's own pinned command. The author's tree was not edited.

## Break

The scope-change check removed from `wholeSourceRefusal`. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureScope.ts
@@ -111,1 +111,1 @@
-  return scopeKeyPart(now) === scopeKeyPart(formScope) ? null : 'scopeChanged'
+  return null
```

## Red

```
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx (28 tests | 1 failed | 27 skipped) 5347ms
   ❯ a tab loaded before the move, once the deployment has moved (7.613.00) (8)
     × never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it 5345ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it
TestingLibraryElementError: Unable to find an element with the text: /would not do what its confirmation said/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ node_modules/@testing-library/dom/dist/query-helpers.js:86:33
 ❯ src/components/SourcesManager/erasurePanels.moved.test.tsx:458:39
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it 486ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it 472ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/SourcesManager/erasurePanels.moved.test.tsx > a tab loaded before the move, once the deployment has moved (7.613.00) > never sends a stale page's whole-source erasure to default: it says why and shows default's form, then sends it 482ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the scope-change check removed from `wholeSourceRefusal`).
- **real_path**: it drives the product's own code (erasureScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own `findByText` of the refusal ("would not do what its confirmation said") never finds it. A refusal not thrown by the panel turns it red at the same line; always sending as the deployment, at its POST comparison.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
