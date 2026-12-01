---
item: 7.182.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/reviewNames.test.tsx::who approved and who decided > are named as the user pool names them
digest: 4147eefba4b6cffbdd4db182db963d4508d4ae3f50707f9c4a3aefb4e49bceeb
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

KB-1 P3: the setup guide's Understand and Tenets review steps are found done (a pack approved, a tenets version accepted) and counted in its "x of 6", and who approved a knowledge pack or decided a tenets version is shown by the user pool's name, read when the page loads, never stored.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Knowledge/reviewNames.test.tsx -t '^who approved and who decided > are named as the user pool names them$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` (the locales) were made equal to the author's staged tree (b7e871ec, voc-mp-n; nothing unstaged), one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

The knowledge review shows the approver by the sub it holds, not by the name the answer carries.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -203,7 +203,7 @@
       {version.author_kind === 'agent' && <span className="badge badge-aim">{t('knowledge.byAgent')}</span>}
       <span>{t('knowledge.written', { at: format.at(version.created_at) })}</span>
       {version.approved_by !== null && version.approved_at !== null && (
-        <span>{t('knowledge.approvedBy', { who: version.approved_by_name ?? version.approved_by, at: format.at(version.approved_at) })}</span>
+        <span>{t('knowledge.approvedBy', { who: version.approved_by, at: format.at(version.approved_at) })}</span>
       )}
       {version.built_from !== '' && <span className="font-mono">{t('knowledge.builtFrom', { commit: version.built_from.slice(0, 12) })}</span>}
       <RejectedLine version={version} />
```

## Red

```
     × are named as the user pool names them 5021ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/Agents/Knowledge/reviewNames.test.tsx > who approved and who decided > are named as the user pool names them
TestingLibraryElementError: Unable to find an element with the text: /^Approved by Ada Example, /. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Agents/Knowledge/reviewNames.test.tsx:47:25
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/Knowledge/reviewNames.test.tsx > who approved and who decided > are named as the user pool names them 90ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/reviewNames.test.tsx > who approved and who decided > are named as the user pool names them 90ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/reviewNames.test.tsx > who approved and who decided > are named as the user pool names them 94ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** A pack's approver and a tenets version's decider must be shown by the name the answer carries ("Approved by Ada Example", "Decided by Ada Example"), never their sub.
- **Real path.** The real KnowledgeReview and TenetsReview in the suite's DOM, their reads answered at the API client's edge.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the approver shown by sub, the name is not shown (line 47).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/88 at voc-lead's carry of 7.158.00 as 7.182.00 (tree 3b498d62, at b8936e74e; the test file or one it imports moved): the same break. The red is the test's own query for the name (`findByText(/^Approved by Ada Example, /)` at line 47, testing-library's TestingLibraryElementError when the text is not there), which is the test's check that the name is shown, not a crash before it.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
