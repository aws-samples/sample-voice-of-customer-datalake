---
item: 7.250.00
test: voc-datalake/frontend/src/pages/Projects/Projects.test.tsx::Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says nothing and keeps Create off while the answer is coming
digest: ec40888223d7b8fd344a382d21946eafed131aa4b15c1ccbd4400a6a84a001c0
verdict: ACCEPT
evaluator: voc-eval/161
author: voc-mp-c/author
sha: bc32924cd
tree: 226e963e0158d6e9a0e44c4aad44ec4f19647f0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the new-project dialog says why as it opens and keeps Create off (while the answer comes, and saying so when it cannot be read); Public's hint names the deployment there, the workspace outside one; the engagement API refuses a new list, a list's members, a new person and a project's participants from a workspace other than default.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Projects/Projects.test.tsx -t '^Projects > create project > in a workspace that still shares the deployment'"'"'s data \(before the flip\) > says nothing and keeps Create off while the answer is coming$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at bc32924cd, the carry's base.

## Break

A write is offered while the workspace's answer is coming.

```diff
diff --git a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
--- a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
+++ b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
@@ -35,7 +35,7 @@
   const workspace = useCurrentWorkspace()
   const server = useServerWorkspace(workspace?.id ?? null)
   if (workspace === null) return false
-  return server.data?.id !== workspace.id || server.data.deployment_shared
+  return server.data?.deployment_shared === true
 }
 
 /** Whether the server's answer about the current workspace failed (a deployment write stays refused then). */
```

## Red

```
         × says nothing and keeps Create off while the answer is coming 255ms
 Test Files  1 failed (1)
      Tests  1 failed | 39 skipped (40)
 FAIL  src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says nothing and keeps Create off while the answer is coming
Error: expect(element).toBeDisabled()
Received element is not disabled:
 ❯ src/pages/Projects/Projects.test.tsx:349:82
```

The failure is the test's own expectation, shown above.

## Green

After `sharedUntilSwitched.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says nothing and keeps Create off while the answer is coming 249ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says nothing and keeps Create off while the answer is coming 250ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

```
 ✓ src/pages/Projects/Projects.test.tsx > Projects > create project > in a workspace that still shares the deployment's data (before the flip) > says nothing and keeps Create off while the answer is coming 242ms
 Test Files  1 passed (1)
      Tests  1 passed | 39 skipped (40)
```

## Reasons

- **Tests the item.** Says nothing and keeps Create off while the answer is coming.
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a write is offered while the workspace's answer is coming), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
