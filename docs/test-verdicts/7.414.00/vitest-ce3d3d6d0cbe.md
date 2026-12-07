---
item: 7.414.00
test: voc-datalake/frontend/src/pages/Library/Library.test.tsx::in a workspace > filters by the workspace's own projects once projects are per workspace
digest: 2ea8ee59b0ee9db9e8a09235c63025039b1509554829785f7228a561d19da244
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Library/Library.test.tsx -t '^in a workspace > filters by the workspace'"'"'s own projects once projects are per workspace$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above), recorded at a2c912d05.

## Break

Projects are linked outside a workspace only, whatever the projects' switch says.

```diff
diff --git a/voc-datalake/frontend/src/workspace/projectLinks.ts b/voc-datalake/frontend/src/workspace/projectLinks.ts
--- a/voc-datalake/frontend/src/workspace/projectLinks.ts
+++ b/voc-datalake/frontend/src/workspace/projectLinks.ts
@@ -18,7 +18,7 @@
 export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
 /** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
 export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
-  return perWorkspace ? inWorkspace : !inWorkspace
+  return !inWorkspace
 }
 
 /**
```

## Red

```
     × filters by the workspace's own projects once projects are per workspace 5143ms
 Test Files  1 failed (1)
      Tests  1 failed | 21 skipped (22)
 FAIL  src/pages/Library/Library.test.tsx > in a workspace > filters by the workspace's own projects once projects are per workspace
TestingLibraryElementError: Unable to find role="combobox" and name "Project"
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/pages/Library/Library.test.tsx:193:43
```

The failure is the test's own expectation, shown above.

## Green

After `projectLinks.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Library/Library.test.tsx > in a workspace > filters by the workspace's own projects once projects are per workspace 162ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Library/Library.test.tsx > in a workspace > filters by the workspace's own projects once projects are per workspace 162ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

```
 ✓ src/pages/Library/Library.test.tsx > in a workspace > filters by the workspace's own projects once projects are per workspace 165ms
 Test Files  1 passed (1)
      Tests  1 passed | 21 skipped (22)
```

## Reasons

- **Tests the item.** Filters by the workspace's own projects once projects are per workspace.
- **Real path.** The web app's own Library page, project links rule, Save to Library hook and session dialog, rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (projects are linked outside a workspace only, whatever the projects' switch says), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
