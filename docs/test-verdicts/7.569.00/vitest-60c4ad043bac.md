---
item: 7.569.00
test: voc-datalake/frontend/src/workspace/sharedUntilSwitched.test.ts::the up-front sentence (no refusal yet) > before the move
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/sharedUntilSwitched.test.ts -t '^the up-front sentence \(no refusal yet\) > before the move$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

Before the move the two refusal keys are swapped, so a plain shared workspace (every=false) is told the every-workspace sentence 'do this outside a workspace.' without the default-workspace way out. (a break of this case's own row)

```diff
diff --git a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
--- a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
+++ b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
@@ -144,7 +144,7 @@
 export function sharedUntilSwitchedText(everyWorkspace = false, moved = isDeploymentMoved(),
   slug: string | undefined = currentWorkspace()?.slug): string {
   if (moved && slug === DEFAULT_WORKSPACE_SLUG) return i18n.t(REFUSAL_KEYS.sharedMovedAskAdministrator, { ns: 'common' })
-  const before = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspace : REFUSAL_KEYS.sharedUntilSwitched
+  const before = everyWorkspace ? REFUSAL_KEYS.sharedUntilSwitched : REFUSAL_KEYS.sharedInEveryWorkspace // voc-eval break
   const after = everyWorkspace ? REFUSAL_KEYS.sharedInEveryWorkspaceMoved : REFUSAL_KEYS.sharedUntilSwitchedMoved
   return i18n.t(moved ? after : before, { ns: 'common' })
 }
```

## Red

```
     × before the move 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/workspace/sharedUntilSwitched.test.ts > the up-front sentence (no refusal yet) > before the move
AssertionError: expected 'People and agents are shared across t…' to be 'Projects, people and agents are share…' // Object.is equality
Expected: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace."
Received: "People and agents are shared across the deployment until workspaces are switched on: do this outside a workspace."
 ❯ src/workspace/sharedUntilSwitched.test.ts:33:44
```

The failure is the test's own expectation, shown above.

## Green

After `sharedUntilSwitched.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence (no refusal yet) > before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence (no refusal yet) > before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > the up-front sentence (no refusal yet) > before the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Before the move.
- **Real path.** Drives the real sharedUntilSwitchedText with the real i18n English common.json copy and the real setDeploymentMoved; no stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (before the move the two refusal keys are swapped, so a plain shared workspace (every=false) is told the every-workspace sentence 'do this outside a workspace.' without the default-workspace way out. (a break of this case's own row)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
