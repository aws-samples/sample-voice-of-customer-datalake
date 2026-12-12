---
item: 7.569.00
test: voc-datalake/frontend/src/workspace/sharedUntilSwitched.test.ts::the up-front sentence in a workspace itself slugged default but refused (not the mark's) > asks an administrator once moved, every workspace refused: false
digest: aefaae9605f7542c41197a846aa403a5372437a69c77242658752d3fa5c72d82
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/sharedUntilSwitched.test.ts -t '^the up-front sentence in a workspace itself slugged default but refused \(not the mark'"'"'s\) > asks an administrator once moved, every workspace refused: false$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

In a refused workspace slugged default after the move, only the every-workspace refusal asks an administrator; the plain one points to default, a dead end. (the break proven for its .each template at train 53; this case is one of its cases)

```diff
diff --git a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
--- a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
+++ b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
@@ -143,7 +143,7 @@
  */
 export function sharedUntilSwitchedText(everyWorkspace = false, moved = isDeploymentMoved(),
   slug: string | undefined = currentWorkspace()?.slug): string {
-  if (moved && slug === DEFAULT_WORKSPACE_SLUG) return i18n.t(REFUSAL_KEYS.sharedMovedAskAdministrator, { ns: 'common' })
+  if (moved && slug === DEFAULT_WORKSPACE_SLUG && everyWorkspace) return i18n.t(REFUSAL_KEYS.sharedMovedAskAdministrator, { ns: 'common' }) // voc-eval break
   const before = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspace : REFUSAL_KEYS.sharedUntilSwitched
   const after = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspaceMoved : REFUSAL_KEYS.sharedUntilSwitchedMoved
   return i18n.t(moved ? after : before, { ns: 'common' })
```

## Red

```
     × asks an administrator once moved, every workspace refused: false 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/workspace/sharedUntilSwitched.test.ts > the up-front sentence in a workspace itself slugged default but refused (not the mark's) > asks an administrator once moved, every workspace refused: false
AssertionError: expected 'Projects, people and agents are share…' to be 'People and agents can\'t be changed i…' // Object.is equality
Expected: "People and agents can't be changed in this workspace until the deployment's move into the default workspace is finished: ask your administrator."
Received: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace."
 ❯ src/workspace/sharedUntilSwitched.test.ts:39:61
```

The failure is the test's own expectation, shown above.

## Green

After `sharedUntilSwitched.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence in a workspace itself slugged default but refused (not the mark's) > asks an administrator once moved, every workspace refused: false 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence in a workspace itself slugged default but refused (not the mark's) > asks an administrator once moved, every workspace refused: false 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence in a workspace itself slugged default but refused (not the mark's) > asks an administrator once moved, every workspace refused: false 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Asks an administrator once moved, every workspace refused: false.
- **Real path.** The real sharedUntilSwitchedText and the English catalog; nothing is stubbed.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (in a refused workspace slugged default after the move, only the every-workspace refusal asks an administrator; the plain one points to default, a dead end. (the break proven for its .each template at train 53; this case is one of its cases)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
