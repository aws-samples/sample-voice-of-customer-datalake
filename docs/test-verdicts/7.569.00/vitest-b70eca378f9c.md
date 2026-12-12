---
item: 7.569.00
test: voc-datalake/frontend/src/workspace/workspaceRefusals.lockstep.test.ts::the shared stores' refusal sentences (sharedUntilSwitched.ts) mirror project_request_scope.py > SHARED_UNTIL_SWITCHED is its key's English copy
digest: 75796bef188ba2eaba5bda4a0d079ad52dec11aaadb608acad3f580bd9a957e5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice E, the web app (docs/multi-workspace.md (e4), "E, owed").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/workspaceRefusals.lockstep.test.ts -t '^the shared stores'"'"' refusal sentences \(sharedUntilSwitched\.ts\) mirror project_request_scope\.py > SHARED_UNTIL_SWITCHED is its key'"'"'s English copy$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

The server's SHARED_UNTIL_SWITCHED sentence is mapped to the moved key, so that refusal is shown as 'do this in the default workspace.' instead of its own words. (a break of this case's own row)

```diff
diff --git a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
--- a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
+++ b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
@@ -123,7 +123,7 @@
  */
 export const SERVER_REFUSAL_SENTENCES: Readonly<Record<string, string>> = Object.fromEntries([
   ['Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a '
-    + 'workspace or in the default workspace.', REFUSAL_KEYS.sharedUntilSwitched],
+    + 'workspace or in the default workspace.', REFUSAL_KEYS.sharedUntilSwitchedMoved], // voc-eval break
   ['People and agents are shared across the deployment until workspaces are switched on: do this outside a workspace.',
     REFUSAL_KEYS.sharedInEveryWorkspace],
   ['Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the '
```

## Red

```
     × SHARED_UNTIL_SWITCHED is its key's English copy 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 40 skipped (41)
 FAIL  src/workspace/workspaceRefusals.lockstep.test.ts > the shared stores' refusal sentences (sharedUntilSwitched.ts) mirror project_request_scope.py > SHARED_UNTIL_SWITCHED is its key's English copy
AssertionError: expected 'Projects, people and agents are share…' to be 'Projects, people and agents are share…' // Object.is equality
Expected: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace."
Received: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace."
 ❯ src/workspace/workspaceRefusals.lockstep.test.ts:145:43
```

The failure is the test's own expectation, shown above.

## Green

After `sharedUntilSwitched.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/workspaceRefusals.lockstep.test.ts > the shared stores' refusal sentences (sharedUntilSwitched.ts) mirror project_request_scope.py > SHARED_UNTIL_SWITCHED is its key's English copy 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ src/workspace/workspaceRefusals.lockstep.test.ts > the shared stores' refusal sentences (sharedUntilSwitched.ts) mirror project_request_scope.py > SHARED_UNTIL_SWITCHED is its key's English copy 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

```
 ✓ src/workspace/workspaceRefusals.lockstep.test.ts > the shared stores' refusal sentences (sharedUntilSwitched.ts) mirror project_request_scope.py > SHARED_UNTIL_SWITCHED is its key's English copy 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 40 skipped (41)
```

## Reasons

- **Tests the item.** SHARED_UNTIL_SWITCHED is its key's English copy.
- **Real path.** Reads the real SHARED_UNTIL_SWITCHED constant from lambda/shared/project_request_scope.py as text and the real SERVER_REFUSAL_SENTENCES with the real i18n English copy; no stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the server's SHARED_UNTIL_SWITCHED sentence is mapped to the moved key, so that refusal is shown as 'do this in the default workspace.' instead of its own words. (a break of this case's own row)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
