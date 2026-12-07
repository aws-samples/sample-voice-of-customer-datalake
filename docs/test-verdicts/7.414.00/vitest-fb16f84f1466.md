---
item: 7.414.00
test: voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx::useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried
digest: 02fbe9bce0d85dbf04d80f0626f5f641d0ec1f22bda694696fbce7a8148d7d7d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Library page and an interview's Save to Library follow the projects' switch, and Save to Library no longer fails inside a workspace.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx -t '^useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 21's frozen tip (the `tree` above), recorded at b57e61415.

## Break

Every refusal of the save is retried without the link, not only the library's refusal of a link here.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
@@ -33,7 +33,6 @@
     return { created: await create(true), linked: true }
   } catch (error) {
     // The server refused the link here (its config and the SPA's disagree for a while): saved without it, and said.
-    if (!isLinkRefusedHere(error)) throw error
     return { created: await create(false), linked: false }
   }
 }
```

## Red

```
     × keeps another 400 of the save an error, never retried 22ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried
AssertionError: expected [ 'proj_1', null ] to strictly equal [ 'proj_1' ]
- Expected
+ Received
+   null,
 ❯ expectRefusedOnce src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx:139:16
 ❯ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx:118:5
```

The failure is the test's own expectation, shown above.

## Green

After `useSaveInterviewToLibrary.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > keeps another 400 of the save an error, never retried 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Keeps another 400 of the save an error, never retried.
- **Real path.** The web app's own Save to Library hook, rendered as the app renders it with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every refusal of the save is retried without the link, not only the library's refusal of a link here), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
