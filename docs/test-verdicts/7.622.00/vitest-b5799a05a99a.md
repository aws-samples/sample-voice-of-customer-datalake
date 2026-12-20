---
item: 7.622.00
test: voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx::ProjectDetail: Remix Documents (7.622.00) > shows no customer-feedback source and never the time-range step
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx -t '^ProjectDetail: Remix Documents \(7\.622\.00\) > shows no customer-feedback source and never the time-range step$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The merge wizard offers the customer-feedback source.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
@@ -386,7 +386,7 @@
       documents={documents}
       contextConfig={contextConfig}
       onContextChange={onContextChange}
-      hideDataSources={['feedback']}
+      hideDataSources={[]} // voc-eval break
       combineDocuments
       selectedOnly
       renderFinalStep={() => (
```

## Red

```
     × shows no customer-feedback source and never the time-range step 180ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > shows no customer-feedback source and never the time-range step
Error: expect(element).not.toBeInTheDocument()
expected document not to contain element, found <input
 ❯ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx:86:88
```

## Green

After `Wizards.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > shows no customer-feedback source and never the time-range step 234ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > shows no customer-feedback source and never the time-range step 215ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > shows no customer-feedback source and never the time-range step 211ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Shows no customer-feedback source and never the time-range step.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the merge wizard offers the customer-feedback source), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard summary and persona hint, 12-20 23:16) at f0a88d99a with 7.622.00's tree.
