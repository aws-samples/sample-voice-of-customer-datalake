---
item: 7.622.00
test: voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx::ProjectDetail: Remix Documents (7.622.00) > says the merge reads only the personas ticked, never that none ticked means all
digest: 3f4faae1ddba192db87196081a3fc466a13b2957413efd87d0a37d8f661bd127
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f0a88d99a
tree: bd386e39de232e8978d80fa21b45f594aab185ef
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The merge wizard says what a merge will read: its summary and its persona step no longer promise every document or persona when none is ticked.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx -t '^ProjectDetail: Remix Documents \(7\.622\.00\) > says the merge reads only the personas ticked, never that none ticked means all$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The merge wizard's persona step says none ticked means all.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
@@ -388,7 +388,6 @@
       onContextChange={onContextChange}
       hideDataSources={['feedback']}
       combineDocuments
-      selectedOnly
       renderFinalStep={() => (
         <div className="space-y-6">
           <div>
```

## Red

```
     × says the merge reads only the personas ticked, never that none ticked means all 216ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > says the merge reads only the personas ticked, never that none ticked means all
TestingLibraryElementError: Unable to find an element with the text: Only the personas you select are used. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx:122:27
```

## Green

After `Wizards.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > says the merge reads only the personas ticked, never that none ticked means all 215ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > says the merge reads only the personas ticked, never that none ticked means all 215ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > says the merge reads only the personas ticked, never that none ticked means all 209ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Says the merge reads only the personas ticked, never that none ticked means all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the merge wizard's persona step says none ticked means all), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard summary and persona hint, 12-20 23:16) at f0a88d99a with 7.622.00's tree.
