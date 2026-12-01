---
item: 7.210.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx::Knowledge review: the document switcher > presses the shown document's segment
digest: d69c979adb858d1312f40f0692b3f095e4e4c2d5d648d4ea7f62ac1a97cddfc1
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: c86d8cde6
tree: 0893ec922f88c314f47a407b5f2c31dc082554a9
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

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c86d8cde6, the carry's base. The tests pin behaviour the commit did not change, so the breaks are the evaluator's own.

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
     × presses the shown document's segment 379ms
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
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 208ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 224ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > presses the shown document's segment 203ms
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
