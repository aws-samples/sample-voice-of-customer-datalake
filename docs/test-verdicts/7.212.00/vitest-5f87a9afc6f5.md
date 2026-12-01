---
item: 7.212.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx::Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject
digest: c653927a47d49703e82a9f648e63b90a028e5d49a45d6471eb08f346a631f25c
verdict: ACCEPT
evaluator: voc-eval/113
author: voc-mp-b/author
sha: 560b1667f
tree: bf2cfac68a91825b81f8aa8fc9428b2e2ae67161
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

On the knowledge review an approver rejects a draft beside Approve, with a reason: Reject asks why before it sends anything, sends `{reason}` alone, says it is rejected, Cancel goes back with focus on its button, and a 409 says the version moved. A rejected version shows Rejected with who, when and why, and offers no Approve or Reject.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx -t '^Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 560b1667f, the carry's base.

## Break

A rejected version's who, when and why line is never shown.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -184,7 +184,7 @@
 function RejectedLine({ version }: Readonly<{ version: PackVersion }>) {
   const { t } = useTranslation('agents')
   const format = useSkillFormats()
-  if (version.status !== 'rejected' || version.rejected_at === null) return null
+  if (version.status === 'rejected') return null
   return (
     <span>{t('knowledge.rejectedBy', { who: version.rejected_by_name ?? version.rejected_by,
       at: format.at(version.rejected_at), reason: version.rejected_reason ?? '' })}</span>
```

## Red

```
     × shows as Rejected with who, when and why, and offers no Approve or Reject 5163ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject
TestingLibraryElementError: Unable to find an element with the text: /^Rejected by Demo Admin, .*: The conventions misread the indent rule.$/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx:97:25
```

No line names who rejected it and why, at the test's `findByText`.

## Green

After `KnowledgeReview.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 170ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 173ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 176ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** A rejected version shows Rejected with who, when and why, and offers no Approve or Reject.
- **Real path.** The real `KnowledgeReview` and its API client, rendered with the shared knowledge-review render, over a routed fetch double (the API's edge) that records what was sent.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the line hidden, the who-and-why text is not found.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
