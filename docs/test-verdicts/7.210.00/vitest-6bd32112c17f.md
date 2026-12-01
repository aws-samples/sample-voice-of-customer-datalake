---
item: 7.210.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx::Knowledge review: the document switcher > presses the shown document's segment
digest: b1398abdee201c76bed3b6619c9cab00a9c34d25f82c8891bd8cca849a1c9c5b
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: 01dde8fe1
tree: 696eed6916b4a6907cea7683f4c36d77ea85c251
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refresh's draft shows what it kept and dropped, and the knowledge review shows it: each package's card has its own document switcher, whose segment for the shown document is the one pressed (aria-pressed), never the one shown first.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx -t '^Knowledge review: the document switcher > presses the shown document'"'"'s segment$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 01dde8fe1, the carry's base. The tests pin behaviour the commit did not change, so the breaks are the evaluator's own.

## Break

The document switcher always presses the first kind, whatever document is shown.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -39,7 +39,7 @@
   const id = useId()
   return (
     <>
-      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={kind} onChange={onChange}
+      <PressedChoices label={t('knowledge.kinds.label')} choices={KNOWLEDGE_KINDS} value={KNOWLEDGE_KINDS[0]} onChange={onChange}
         display={(choice) => t(`knowledge.kinds.${choice}`)} className="tabs-track hidden w-fit flex-wrap sm:flex"
         pressedClassName="tab tab-active" idleClassName="tab" />
       <div className="sm:hidden">
```

## Red

```
     × presses the shown document's segment 196ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment
Error: expect(element).toHaveAttribute("aria-pressed", "true") // element.getAttribute("aria-pressed") === "true"
Expected the element to have attribute:
Received:
 ❯ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx:59:67
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 195ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 423ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 260ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** The switcher presses the shown document's segment (aria-pressed true on Conventions once chosen).
- **Real path.** The real `KnowledgeReview` and `PressedChoices` over a stubbed fetch answering the knowledge routes (the test's literal packages and versions).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the first kind always pressed, Conventions is not (line 61).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/111 on tree 0893ec92 (the tests' shared BASE and version moved into knowledgeTestData.ts for jscpd, so their digests moved; no assertion changed): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/111 on tree 696eed69, at 01dde8fe1 (the shared fixtures moved to src/test/knowledgeReviewFixtures.ts, so the tests' imports and digests moved; no assertion changed): the same break; the Break, Red and Green above are this run's.
