---
item: 7.617.00
test: voc-datalake/frontend/e2e/tests/agents-own-workspace.spec.ts::a workspace with its own data runs its own agents > Agents in juniper lists neither acme's agent nor the deployment's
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/agents-own-workspace.spec.ts -g '(^| )a workspace with its own data runs its own agents Agents in juniper lists neither acme'"'"'s agent nor the deployment'"'"'s$'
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
[1/1] [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's
  1) [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's 
    Error: expect(locator).toHaveCount(expected) failed
    Expected: 0
    Received: 2
      - Expect "toHaveCount" getByText('Delivery pain → prototype') with timeout 15000ms
      - waiting for getByText('Delivery pain → prototype')
        34 × locator resolved to 2 elements
           - unexpected value "2"
      91 |     await expect.poll(() => calls.length).toBeGreaterThan(0)
      92 |     await expect(page.getByText(OWN_AGENT)).toHaveCount(0)
    > 93 |     await expect(page.getByText(DEPLOYMENT_AGENT)).toHaveCount(0)
  1 failed
    [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's
  1 passed (4.2s)
```

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's
  1 passed (4.0s)
```

```
[1/1] [admin] › tests/agents-own-workspace.spec.ts:86:3 › a workspace with its own data runs its own agents › Agents in juniper lists neither acme's agent nor the deployment's
  1 passed (4.1s)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (in a workspace with its own data, the calls stay in the deployment's scope).
- **real_path**: it drives the product's own code (agentsCallScope.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
