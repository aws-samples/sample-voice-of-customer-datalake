---
item: 7.622.00
test: voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx::ProjectDetail: Remix Documents (7.622.00) > lists the two documents ticked and asks for them with feedback off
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx -t '^ProjectDetail: Remix Documents \(7\.622\.00\) > lists the two documents ticked and asks for them with feedback off$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A merge asks for the customer feedback.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts b/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
@@ -369,7 +369,7 @@
       instructions: mergeConfig.instructions,
       selected_document_ids: [...contextConfig.selectedDocumentIds, ...contextConfig.selectedResearchIds],
       selected_persona_ids: contextConfig.selectedPersonaIds,
-      use_feedback: contextConfig.useFeedback,
+      use_feedback: true, // voc-eval break
       feedback_sources: contextConfig.sources,
       feedback_categories: contextConfig.categories,
       days: contextConfig.days,
```

## Red

```
     × lists the two documents ticked and asks for them with feedback off 5408ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > lists the two documents ticked and asks for them with feedback off
AssertionError: expected "vi.fn()" to be called once with arguments: [ 'proj-1', ObjectContaining{…} ]
-   ObjectContaining {
+   {
+     "days": 30,
+     "instructions": "Create an improved version...",
+     "output_type": "prfaq",
+     "response_language": "en",
-     "use_feedback": false,
+     "selected_persona_ids": [],
+     "title": "Checkout, merged",
+     "use_feedback": true,
 ❯ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx:111:52
```

## Green

After `useProjectData.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > lists the two documents ticked and asks for them with feedback off 401ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > lists the two documents ticked and asks for them with feedback off 386ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.mergeWizard.test.tsx > ProjectDetail: Remix Documents (7.622.00) > lists the two documents ticked and asks for them with feedback off 393ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Lists the two documents ticked and asks for them with feedback off.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a merge asks for the customer feedback), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.622.00's (voc-mp-d's merge wizard summary and persona hint, 12-20 23:16) at f0a88d99a with 7.622.00's tree.
