---
item: 7.210.00
test: voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx::Knowledge review: the document switcher > keeps each package's switcher its own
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx -t '^Knowledge review: the document switcher > keeps each package'"'"'s switcher its own$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c86d8cde6, the carry's base. The tests pin behaviour the commit did not change, so the breaks are the evaluator's own.

## Break

Every package's card shares one chosen document (a module-level choice), not its own.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
--- a/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Knowledge/KnowledgeReview.tsx
@@ -9,7 +9,7 @@
  *
  * @module pages/Agents/Knowledge/KnowledgeReview
  */
-import { useId, useState } from 'react'
+import { useEffect, useId, useState } from 'react'
 import { useMutation, useQueryClient } from '@tanstack/react-query'
 import { useTranslation } from 'react-i18next'
 import { GitPullRequest, Loader2 } from 'lucide-react'
@@ -34,6 +34,14 @@
   () => engineeringKnowledgeApi.packVersion(connection, segment, version ?? 0), version !== null)
 
 /** The seven documents' switcher: segments from `sm`, a select below it (the same choice). */
+let sharedKind: KnowledgeKind = 'architecture'
+const sharedListeners = new Set<() => void>()
+function useSharedKind(): [KnowledgeKind, (k: KnowledgeKind) => void] {
+  const [, force] = useState(0)
+  useEffect(() => { const l = () => { force((n) => n + 1) }; sharedListeners.add(l); return () => { sharedListeners.delete(l) } }, [])
+  return [sharedKind, (k) => { sharedKind = k; sharedListeners.forEach((l) => { l() }) }]
+}
+
 function KindSwitcher({ kind, onChange }: Readonly<{ kind: KnowledgeKind; onChange: (kind: KnowledgeKind) => void }>) {
   const { t } = useTranslation('agents')
   const id = useId()
@@ -138,7 +146,7 @@
   const selectId = useId()
   const versions = versionsNewestFirst(pkg)
   const [chosen, setChosen] = useState<number | null>(null)
-  const [kind, setKind] = useState<KnowledgeKind>('architecture')
+  const [kind, setKind] = useSharedKind()
   const [view, setView] = useState<View>('compare')
   const number = chosen ?? versionToReview(pkg)
   const version = versions.find((each) => each.version === number)
```

## Red

```
     × keeps each package's switcher its own 361ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > keeps each package's switcher its own
Error: expect(element).toHaveAttribute("aria-pressed", "true") // element.getAttribute("aria-pressed") === "true"
Expected the element to have attribute:
Received:
 ❯ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx:77:8
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > keeps each package's switcher its own 190ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > keeps each package's switcher its own 278ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
✓ src/pages/Agents/Knowledge/KnowledgeReview.pressed.test.tsx > Knowledge review: the document switcher > keeps each package's switcher its own 187ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Each package's switcher is its own: a choice in one card does not press another's.
- **Real path.** The real `KnowledgeReview` and `PressedChoices` over a stubbed fetch answering the knowledge routes (the test's literal packages and versions).
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With one shared choice, the other card's Architecture is not pressed (line 79).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/111 on tree 0893ec92 (the tests' shared BASE and version moved into knowledgeTestData.ts for jscpd, so their digests moved; no assertion changed): the same break; the Break, Red and Green above are this run's.
