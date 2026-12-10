---
item: 7.528.00
test: voc-datalake/lib/utils/discard-workspace.test.ts::-c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it
digest: 32c16c401672fe8b4a9e0457a3fc65924780d3cc2807f9df3a1c1136b27296c8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: a discard with the engineering agents on, the owner's decision 4 of 2026-12-09: its own engineering sweep, its IAM scoped to default's engineering data only (tenet 6).

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/discard-workspace.test.ts -t '^-c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to train 38's frozen tip (the `tree` above), with voc-lead's two edited test files (the named tests) overlaid, recorded at ecf475a6b.

## Break

A deployment without the hard delete is no longer refused the flag.

```diff
diff --git a/voc-datalake/lib/utils/discard-workspace.ts b/voc-datalake/lib/utils/discard-workspace.ts
--- a/voc-datalake/lib/utils/discard-workspace.ts
+++ b/voc-datalake/lib/utils/discard-workspace.ts
@@ -41,7 +41,7 @@
     throw new Error(`-c ${DISCARD_WORKSPACE_CONTEXT_KEY} is for a discard before the cut-over, and ` +
       `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY} is set only at the cut-over: drop one of them.`);
   }
-  if (!workspaceHardDeleteEnabled(scope)) {
+  if (!workspaceHardDeleteEnabled(scope) && Number.isNaN(0)) {  // voc-eval3 break
     throw new Error(`-c ${DISCARD_WORKSPACE_CONTEXT_KEY} needs -c ${WORKSPACE_HARD_DELETE_CONTEXT}=true: the discard ` +
       'runs in the workspace delete job.');
   }
```

## Red

```
     × refuses a deployment without the hard delete, which has no job to give it 30ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/discard-workspace.test.ts > -c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it
AssertionError: expected [Function] to throw an error
- Expected:
+ Received:
 ❯ lib/utils/discard-workspace.test.ts:40:81
```

The failure is the test's own expectation, shown above.

## Green

After `discard-workspace.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ lib/utils/discard-workspace.test.ts > -c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/utils/discard-workspace.test.ts > -c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it 28ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/utils/discard-workspace.test.ts > -c discardWorkspace > refuses a deployment without the hard delete, which has no job to give it 29ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** Refuses a deployment without the hard delete, which has no job to give it.
- **Real path.** The real flag's reader (lib/utils/discard-workspace.ts and lib/utils/engineering-workspace.ts) on a CDK scope's context as CDK gives it; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a deployment without the hard delete is no longer refused the flag), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
