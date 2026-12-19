---
item: 7.617.00
test: voc-datalake/frontend/e2e/tests/agent-header-phone.spec.ts::an automation's header on a phone > at 360 the name keeps its own line and the actions wrap below it
digest: 47f3b62e89a513b4e391d5864b8f83dd2ea58777bb3b9876bace47cb21889044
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/agent-header-phone.spec.ts -g '(^| )an automation'"'"'s header on a phone at 360 the name keeps its own line and the actions wrap below it$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through the 18:49 Kiro pins applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The header's name column is back to `min-w-0`, so on a phone it shrinks beside the actions. In the scratch tree:

```diff
--- a/voc-datalake/frontend/src/pages/Agents/Automations/AutomationHeader.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/Automations/AutomationHeader.tsx
@@ -63,1 +63,1 @@
-        <div className="mr-auto min-w-[min(16rem,100%)] flex-1 space-y-0.5">
+        <div className="mr-auto min-w-0 flex-1 space-y-0.5">
```

## Red

```
[1/1] [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it
  1) [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it 
    Error: expect(received).toStrictEqual(expected) // deep equality
    - Expected  - 3
    + Received  + 3
    -   "below": true,
    -   "short": true,
    -   "wide": true,
    +   "below": false,
    +   "short": false,
    +   "wide": false,
  1 failed
    [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it 
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone (each on a fresh mock):

```
[1/1] [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it
  1 passed (4.0s)
```

```
[1/1] [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it
  1 passed (3.7s)
```

```
[1/1] [admin] › tests/agent-header-phone.spec.ts:42:3 › an automation's header on a phone › at 360 the name keeps its own line and the actions wrap below it
  1 passed (3.7s)
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the header's name column is back to `min-w-0`, so on a phone it shrinks beside the actions).
- **real_path**: it drives the product's own code (AutomationHeader.tsx) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a playwright test the gate's own command runs, named by itself.
