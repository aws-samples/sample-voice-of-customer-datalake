---
item: 7.622.00
test: voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.test.tsx::ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > says none selected for documents when none is ticked, never all of them
digest: b2ff61ce70ba6d2c8160c9b5d51b5c140ef2c675b172dff3f8cc94d8a5da7702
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/DataSourceWizard/ContextSummary.test.tsx -t '^ContextSummary > A selected-only summary \(the merge wizard, 7\.622\.00\) > says none selected for documents when none is ticked, never all of them$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A selected-only summary still says all the documents when none is ticked.

```diff
diff --git a/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx b/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
--- a/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
+++ b/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
@@ -88,7 +88,7 @@
   const { t } = useTranslation('components')
   if (selectedOnly) {
     const none = t('components:dataSourceWizard.noneSelected')
-    return { personas: none, documents: none, research: none }
+    return { personas: none, documents: t('components:dataSourceWizard.allDocuments', { count: counts.documents }), research: none } // voc-eval break
   }
   return {
     personas: t('components:dataSourceWizard.allPersonas', { count: counts.personas }),
```

## Red

```
       × says none selected for documents when none is ticked, never all of them 38ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
 FAIL  src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > says none selected for documents when none is ticked, never all of them
Error: expect(element).toHaveTextContent()
 ❯ src/components/DataSourceWizard/ContextSummary.test.tsx:191:52
```

## Green

After `ContextSummary.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > says none selected for documents when none is ticked, never all of them 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > says none selected for documents when none is ticked, never all of them 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > says none selected for documents when none is ticked, never all of them 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** Says none selected for documents when none is ticked, never all of them.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a selected-only summary still says all the documents when none is ticked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard summary and persona hint, 12-20 23:16) at f0a88d99a with 7.622.00's tree.
