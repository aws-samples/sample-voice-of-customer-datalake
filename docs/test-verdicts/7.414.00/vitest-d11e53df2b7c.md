---
item: 7.414.00
test: voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx::useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace (its 400)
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx -t '^useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace \(its 400\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 21's frozen tip (the `tree` above), recorded at b57e61415.

## Break

A link the library refuses here fails the save instead of saving without it.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts
@@ -33,7 +33,7 @@
     return { created: await create(true), linked: true }
   } catch (error) {
     // The server refused the link here (its config and the SPA's disagree for a while): saved without it, and said.
-    if (!isLinkRefusedHere(error)) throw error
+    throw error
     return { created: await create(false), linked: false }
   }
 }
```

## Red

```
     × saves without the link, and says so, when the library refuses the link in a workspace (its 400) 1014ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
You called act(async () => ...) without await. This could lead to unexpected testing behaviour, interleaving multiple act calls and mixing their scopes. You should - await act(async () => ...);
 FAIL  src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace (its 400)
AssertionError: expected [] to have a length of 1 but got +0
- Expected
+ Received
- 1
+ 0
 ❯ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx:110:47
ApiError: Linking a library item to a project is not available in a workspace yet.
 ❯ POST /projects/library src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx:102:39
 ❯ src/test/fetchApiRoutes.ts:77:30
 ❯ Mock node_modules/vitest/dist/chunks/spy.DDMXghXv.js:353:40
 ❯ fetchApi src/test/fetchApiRoutes.ts:31:9
 ❯ Object.create src/api/libraryApi.ts:79:35
 ❯ create src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts:28:52
 ❯ createItem src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts:33:29
 ❯ saveToLibrary src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts:46:37
 ❯ process.processTicksAndRejections ../../node:internal/process/task_queues:104:5
 ❯ Object.mutationFn src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.ts:64:22
Serialized Error: { status: 400, code: undefined, runId: undefined, checks: undefined, imported: undefined }
- the error was thrown while Vitest was running this test, or
- the error was thrown after the test completed, and this was the most recent test at that point.
```

The failure is the test's own expectation, shown above.

## Green

After `useSaveInterviewToLibrary.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace (its 400) 64ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace (its 400) 63ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/voice/useSaveInterviewToLibrary.test.tsx > useSaveInterviewToLibrary > saves without the link, and says so, when the library refuses the link in a workspace (its 400) 64ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Saves without the link, and says so, when the library refuses the link in a workspace (its 400).
- **Real path.** The web app's own Save to Library hook, rendered as the app renders it with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a link the library refuses here fails the save instead of saving without it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
