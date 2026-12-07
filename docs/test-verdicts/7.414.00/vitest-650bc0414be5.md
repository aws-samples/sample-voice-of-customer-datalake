---
item: 7.414.00
test: voc-datalake/frontend/src/workspace/projectLinks.test.ts::projectsLinkable > is outside a workspace before the switch, inside one after it
digest: e4c6172709f22346f383f9b40bd4595ecb661f97f64780a3e72c1a417662df53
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/projectLinks.test.ts -t '^projectsLinkable > is outside a workspace before the switch, inside one after it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 18's frozen tip (the `tree` above), recorded at a2c912d05.

## Break

Where projects can be linked is swapped: inside a workspace before the switch, outside one after it.

```diff
diff --git a/voc-datalake/frontend/src/workspace/projectLinks.ts b/voc-datalake/frontend/src/workspace/projectLinks.ts
--- a/voc-datalake/frontend/src/workspace/projectLinks.ts
+++ b/voc-datalake/frontend/src/workspace/projectLinks.ts
@@ -18,7 +18,7 @@
 export const LINK_NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
 /** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
 export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
-  return perWorkspace ? inWorkspace : !inWorkspace
+  return perWorkspace ? !inWorkspace : inWorkspace
 }
 
 /**
```

## Red

```
     × is outside a workspace before the switch, inside one after it 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/workspace/projectLinks.test.ts > projectsLinkable > is outside a workspace before the switch, inside one after it
AssertionError: expected [ false, true, true, false ] to strictly equal [ true, false, false, true ]
- Expected
+ Received
-   true,
-   false,
+   true,
+   false,
 ❯ src/workspace/projectLinks.test.ts:26:66
```

The failure is the test's own expectation, shown above.

## Green

After `projectLinks.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/projectLinks.test.ts > projectsLinkable > is outside a workspace before the switch, inside one after it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/workspace/projectLinks.test.ts > projectsLinkable > is outside a workspace before the switch, inside one after it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/workspace/projectLinks.test.ts > projectsLinkable > is outside a workspace before the switch, inside one after it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Is outside a workspace before the switch, inside one after it.
- **Real path.** The web app's own Library page, project links rule, Save to Library hook and session dialog, rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (where projects can be linked is swapped: inside a workspace before the switch, outside one after it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
