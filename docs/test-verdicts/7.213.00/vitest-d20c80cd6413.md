---
item: 7.213.00
test: voc-datalake/frontend/src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx::a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted
digest: 8bff7e2f02f032e93a559c0c703cab442ced4e78771f0852c6a83a1ddd9e318f
verdict: ACCEPT
evaluator: voc-eval/114
author: voc-mp-b/author
sha: 996355443
tree: 040719b67832a437339b73c045d74a62114c31a8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A rejected knowledge-pack version's documents say Rejected: their read-only reason is `rejected` (never the draft's proposal note, nor the approved version's Accepted), and the note says it never changes and the agents never read it. Skills and tenets read a rejected version the same way.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx -t '^a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 996355443, the carry's base.

## Break

A rejected version is read only as a draft is (the rejected status not told apart).

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/documents/knowledgeDocument.ts b/voc-datalake/frontend/src/pages/Agents/documents/knowledgeDocument.ts
--- a/voc-datalake/frontend/src/pages/Agents/documents/knowledgeDocument.ts
+++ b/voc-datalake/frontend/src/pages/Agents/documents/knowledgeDocument.ts
@@ -35,7 +35,6 @@
  * note nor the approved one's "Accepted"); a draft is approved or rejected, never edited.
  */
 function knowledgeReadOnlyReason(status: string): ReadOnlyReason {
-  if (status === 'rejected') return 'rejected'
   return status === 'approved' ? 'decided' : 'proposalOnly'
 }
 
```

## Red

```
     × is read only as rejected, never as a proposal or as accepted 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx > a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted
AssertionError: expected [ 'proposalOnly', 'decided', …(1) ] to strictly equal [ 'proposalOnly', 'decided', …(1) ]
- Expected
+ Received
-   "rejected",
+   "proposalOnly",
 ❯ src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx:14:8
```

The read-only reasons differ, at the test's `toStrictEqual`.

## Green

After `knowledgeDocument.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx > a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx > a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Agents/documents/knowledgeDocument.rejected.test.tsx > a rejected knowledge-pack version > is read only as rejected, never as a proposal or as accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** A knowledge-pack version is read only as a proposal when a draft, decided when approved, and rejected when rejected.
- **Real path.** The real `knowledgeAdapter` and the real `ReadOnlyNote` with the app's own English strings; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With rejected not told apart, its reason is the draft's.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
