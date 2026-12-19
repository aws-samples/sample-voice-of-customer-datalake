---
item: 7.617.00
test: voc-datalake/frontend/src/api/agentsApi.scope.test.ts::the agents' and workflows' calls name the workspace whose data they are > in a workspace with its own data: that workspace's, for the agents and the workflows
digest: 17346beb02cdb30ed4cc795a316b5337c4ddc969eef7d6d7e56408971221f173
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/agentsApi.scope.test.ts -t '^the agents'"'"' and workflows'"'"' calls name the workspace whose data they are > in a workspace with its own data: that workspace'"'"'s, for the agents and the workflows$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W1c v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

In a workspace with its own data, the calls stay in the deployment's scope. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/workspace/agentsCallScope.ts
+++ b/voc-datalake/frontend/src/workspace/agentsCallScope.ts
@@ -45,1 +45,1 @@
-  return answer.id === workspace.id && !answer.deployment_shared ? 'workspace' : 'deployment'
+  return 'deployment'
```

## Red

```
 ❯ src/api/agentsApi.scope.test.ts (9 tests | 1 failed | 8 skipped) 8ms
   ❯ the agents' and workflows' calls name the workspace whose data they are (9)
     × in a workspace with its own data: that workspace's, for the agents and the workflows 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/api/agentsApi.scope.test.ts > the agents' and workflows' calls name the workspace whose data they are > in a workspace with its own data: that workspace's, for the agents and the workflows
AssertionError: expected "vi.fn()" to be called with arguments: [ '/agents', undefined, 'workspace' ]
Received:
-   "workspace",
+   "deployment",
-   "/agents",
+   "/workflows",
-   "workspace",
+   "deployment",
 ❯ src/api/agentsApi.scope.test.ts:55:22
     55|     expect(fetchApi).toHaveBeenCalledWith('/agents', undefined, 'works…
     56|     expect(fetchApi).toHaveBeenCalledWith('/workflows', undefined, 'wo…
     57|     expect(current).toHaveBeenCalledTimes(1)   // (asked once for the …
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ src/api/agentsApi.scope.test.ts > the agents' and workflows' calls name the workspace whose data they are > in a workspace with its own data: that workspace's, for the agents and the workflows 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/api/agentsApi.scope.test.ts > the agents' and workflows' calls name the workspace whose data they are > in a workspace with its own data: that workspace's, for the agents and the workflows 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ src/api/agentsApi.scope.test.ts > the agents' and workflows' calls name the workspace whose data they are > in a workspace with its own data: that workspace's, for the agents and the workflows 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (in a workspace with its own data, the calls stay in the deployment's scope).
- **real_path**: it drives the product's own code (agentsCallScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
