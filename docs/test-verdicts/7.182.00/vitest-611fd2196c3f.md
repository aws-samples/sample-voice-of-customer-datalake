---
item: 7.182.00
test: voc-datalake/frontend/src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts::the review steps > are done once a pack is approved and a tenets version accepted
digest: 049c4dcb3ff3e2bd285d67b42fb4c0408bce4033e46b0add017e4a13d06b8743
verdict: ACCEPT
evaluator: voc-eval/88
author: voc-mp-b/author
sha: b8936e74e
tree: 3b498d625de0966832d287b5994e771823a060f4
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts -t '^the review steps > are done once a pack is approved and a tenets version accepted$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` (the locales) were made equal to the author's staged tree (b7e871ec, voc-mp-n; nothing unstaged), one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

The guide's rules never find the review steps done (`understand` and `tenets` answer false whatever the reviews say).

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/SetupGuide/setupGuideRules.ts b/voc-datalake/frontend/src/pages/Agents/SetupGuide/setupGuideRules.ts
--- a/voc-datalake/frontend/src/pages/Agents/SetupGuide/setupGuideRules.ts
+++ b/voc-datalake/frontend/src/pages/Agents/SetupGuide/setupGuideRules.ts
@@ -195,7 +195,7 @@
 
 function detected(step: SetupStepId, facts: GuideFacts): boolean {
   if (step === 'prerequisites') return prerequisitesMet(facts)
-  if (step === 'understand' || step === 'tenets') return facts.reviews?.[step] === true
+  if (step === 'understand' || step === 'tenets') return false
   return isAutomationStep(step) && automationDone(findAutomations(facts.agents)[step])
 }
 
```

## Red

```
     × are done once a pack is approved and a tenets version accepted 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts > the review steps > are done once a pack is approved and a tenets version accepted
AssertionError: expected [ 'review', 'review' ] to strictly equal [ 'done', 'done' ]
- Expected
+ Received
-   "done",
-   "done",
+   "review",
+   "review",
 ❯ src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts:26:96
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts > the review steps > are done once a pack is approved and a tenets version accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
✓ src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts > the review steps > are done once a pack is approved and a tenets version accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
✓ src/pages/Agents/SetupGuide/setupGuideRules.reviews.test.ts > the review steps > are done once a pack is approved and a tenets version accepted 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** With a pack approved and a tenets version accepted, the guide's rules must answer both review steps done.
- **Real path.** The guide's real rules (`setupGuideRules.ts`) over the facts the page reads; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the review steps never found done, they read as still to review (line 26).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/88 at voc-lead's carry of 7.158.00 as 7.182.00 (tree 3b498d62, at b8936e74e; the test file or one it imports moved, or the pinned command: the CDK suite's from voc-datalake since 7.162.01): the same break; the Command, Break, Red and Green above are this run's.
