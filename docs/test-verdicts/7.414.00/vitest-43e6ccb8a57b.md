---
item: 7.414.00
test: voc-datalake/frontend/src/workspace/projectLinks.lockstep.test.ts::the project link refusals, in step with the server > reads the library's refusal in a workspace as the server raises it
digest: db84fd002bc0b33e477c6fc710324c7d524580f5da418d0d4b049937fb5855f7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/projectLinks.lockstep.test.ts -t '^the project link refusals, in step with the server > reads the library'"'"'s refusal in a workspace as the server raises it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above), recorded at a2c912d05.

## Break

The web app reads the library's refusal by another text than the server raises (its last word dropped).

```diff
diff --git a/voc-datalake/frontend/src/workspace/projectLinks.ts b/voc-datalake/frontend/src/workspace/projectLinks.ts
--- a/voc-datalake/frontend/src/workspace/projectLinks.ts
+++ b/voc-datalake/frontend/src/workspace/projectLinks.ts
@@ -15,7 +15,7 @@
 
 /** = lambda/shared/library_routes.py NOT_IN_A_WORKSPACE (projectLinks.lockstep.test.ts): a workspace's library
  *  refusing a link before the projects' switch. */
-export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
+export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace.'
 /** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
 export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
   return perWorkspace ? inWorkspace : !inWorkspace
```

## Red

```
     × reads the library's refusal in a workspace as the server raises it 5ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/workspace/projectLinks.lockstep.test.ts > the project link refusals, in step with the server > reads the library's refusal in a workspace as the server raises it
AssertionError: expected 'Linking a library item to a project i…' to be 'Linking a library item to a project i…' // Object.is equality
Expected: "Linking a library item to a project is not available in a workspace."
Received: "Linking a library item to a project is not available in a workspace yet."
 ❯ src/workspace/projectLinks.lockstep.test.ts:21:65
```

The failure is the test's own expectation, shown above.

## Green

After `projectLinks.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/projectLinks.lockstep.test.ts > the project link refusals, in step with the server > reads the library's refusal in a workspace as the server raises it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/workspace/projectLinks.lockstep.test.ts > the project link refusals, in step with the server > reads the library's refusal in a workspace as the server raises it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/workspace/projectLinks.lockstep.test.ts > the project link refusals, in step with the server > reads the library's refusal in a workspace as the server raises it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Reads the library's refusal in a workspace as the server raises it.
- **Real path.** The web app's own Library page, project links rule, Save to Library hook and session dialog, rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the web app reads the library's refusal by another text than the server raises (its last word dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
