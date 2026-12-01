---
item: 7.212.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx::Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject
digest: 4cc1c9d1342170ae464dbecdcf63a950bce46caf1f4653365e97d062d7bee414
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-b/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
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
     × shows as Rejected with who, when and why, and offers no Approve or Reject 5149ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject
TestingLibraryElementError: Unable to find an element with the text: /^Rejected by Demo Admin, .*: The conventions misread the indent rule.$/. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx:97:25
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 160ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 159ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.reject.test.tsx > Knowledge review: a rejected version > shows as Rejected with who, when and why, and offers no Approve or Reject 159ms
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
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
