---
item: 7.622.00
test: voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.test.tsx::ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > lists the two documents ticked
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/DataSourceWizard/ContextSummary.test.tsx -t '^ContextSummary > A selected-only summary \(the merge wizard, 7\.622\.00\) > lists the two documents ticked$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The summary lists only the first document ticked.

```diff
diff --git a/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx b/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
--- a/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
+++ b/voc-datalake/frontend/src/components/DataSourceWizard/ContextSummary.tsx
@@ -103,7 +103,7 @@
   const selectedPersonas = personas.filter(p => config.selectedPersonaIds.includes(p.persona_id))
   const researchDocs = documents.filter(d => d.document_type === 'research')
   const otherDocs = documents.filter(d => d.document_type !== 'research')
-  const selectedDocs = otherDocs.filter(d => config.selectedDocumentIds.includes(d.document_id))
+  const selectedDocs = otherDocs.filter(d => config.selectedDocumentIds.includes(d.document_id)).slice(0, 1) // voc-eval break
   const selectedResearch = researchDocs.filter(d => config.selectedResearchIds.includes(d.document_id))
   const empty = useEmptyListLabels(selectedOnly, {
     personas: personas.length, documents: otherDocs.length, research: researchDocs.length,
```

## Red

```
       × lists the two documents ticked 28ms
 Test Files  1 failed (1)
      Tests  1 failed | 27 skipped (28)
 FAIL  src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > lists the two documents ticked
Error: expect(element).toHaveTextContent()
 ❯ src/components/DataSourceWizard/ContextSummary.test.tsx:198:59
```

## Green

After `ContextSummary.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > lists the two documents ticked 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > lists the two documents ticked 24ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

```
 ✓ src/components/DataSourceWizard/ContextSummary.test.tsx > ContextSummary > A selected-only summary (the merge wizard, 7.622.00) > lists the two documents ticked 25ms
 Test Files  1 passed (1)
      Tests  1 passed | 27 skipped (28)
```

## Reasons

- **Tests the item.** Lists the two documents ticked.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the summary lists only the first document ticked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard summary and persona hint, 12-20 23:16) at f0a88d99a with 7.622.00's tree.
