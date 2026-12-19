---
item: 7.617.00
test: voc-datalake/frontend/e2e/tests/agents-own-workspace.spec.ts::a workspace with its own data runs its own agents > Run now on acme's agent sends acme's X-Workspace-Id
digest: ee306e9c13bb4dedcaa0bcff0189d423f53557c318d2f57545a21e37fb7c3500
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/agents-own-workspace.spec.ts -g '(^| )a workspace with its own data runs its own agents Run now on acme'"'"'s agent sends acme'"'"'s X-Workspace-Id$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W1c v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The agents API's calls stay in the deployment's scope whatever the workspace. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/api/agentsApi.ts
+++ b/voc-datalake/frontend/src/api/agentsApi.ts
@@ -434,1 +434,1 @@
-  fetchInScope<T>(endpoint, options, await agentsCallScope())
+  fetchInScope<T>(endpoint, options, await agentsCallScope() && 'deployment')
```

## Red

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id
  1) [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id 
    Error: expect(locator).toBeVisible() failed
    Expected: visible
    Error: element(s) not found
      - Expect "toBeVisible" getByRole('heading', { name: 'Trail gear returns watch' }) with timeout 15000ms
      - waiting for getByRole('heading', { name: 'Trail gear returns watch' })
    > 76 |     await expect(page.getByRole('heading', { name: OWN_AGENT })).toBeVisible()
  1 failed
    [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id
  1 passed (4.1s)
```

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:72:3 › a workspace with its own data runs its own agents › Run now on acme's agent sends acme's X-Workspace-Id
  1 passed (4.3s)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the agents API's calls stay in the deployment's scope whatever the workspace).
- **real_path**: it drives the product's own code (agentsApi.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
