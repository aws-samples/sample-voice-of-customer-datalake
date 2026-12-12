---
item: 7.258.00
test: voc-datalake/lambda/stream/src/plan-step/deployment-shared.test.ts::a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither)
digest: dd1206247b51ccab287762f073601ca89065dd1de4f3f9cd54cf66677b5d99e0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan approved in a workspace that still shares the deployment's data no longer creates the deployment's agent or flow: its create_agent, create_workflow and duplicate_workflow steps fail for good with the server's sentence, nothing sent; in the default workspace, outside one and after the flip they go on; the copy's flip is the server's; voc-plan-step may read a workspace's META only as pk, sk and slug.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/deployment-shared.test.ts -t '^a plan'"'"'s automation create from a workspace that still shares the deployment'"'"'s data > a membership with no sharing read is refused too \(a defensive branch: production builds both or neither\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at c1234825a, the carry's base.

## Break

With no sharing read the create goes on (fails open). (Refitted at train 55 to the code as slice D and its fix left it: the same break of the same rule; the defensive branch now returns SHARED_SENTENCE instead of SHARED_UNTIL_SWITCHED, and the last line calls refusalIn instead of sharesDeployment.)

```diff
--- a/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/deployment-shared.ts
@@ -1,1 +1,1 @@
-  if (deps.sharing === undefined) return SHARED_SENTENCE;
+  if (deps.sharing === undefined) return undefined;
```

## Red

```
   → expected { status: 'done', …(3) } to match object { status: 'failed', …(2) }
 FAIL  src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither)
AssertionError: expected { status: 'done', …(3) } to match object { status: 'failed', …(2) }
- Expected
+ Received
    139|     expect(w.calls).toStrictEqual([]);
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 8ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 8ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

```
✓ src/plan-step/deployment-shared.test.ts > a plan's automation create from a workspace that still shares the deployment's data > a membership with no sharing read is refused too (a defensive branch: production builds both or neither) 8ms
Test Files  1 passed (1)
Tests  1 passed | 23 skipped (24)
```

## Reasons

- **Tests the item.** A membership with no sharing read is refused too (a defensive branch: production builds both or neither).
- **Real path.** The real plan step (`plan-step/deployment-shared.ts`) through runPlanStep and the real sharing read, and the CDK stack synthesised; nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (with no sharing read the create goes on (fails open)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 045d780a at b9d92a780 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at b9d92a780 as 7.258.00, taken for voc-eval/220 (voc-lead's 12:11, which gave voc-eval2 7.574.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
