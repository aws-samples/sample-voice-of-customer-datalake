---
item: 7.468.00
test: voc-datalake/frontend/src/pages/Agents/Automations/automationState.noOwner.test.ts::an automation that is on with no owner > is read the same for an engineering automation once its own rules pass
digest: b25e64d4893b8004b1ea58473b9ecc3491b57b242266af06be726fef543bc67a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Agents page says when an automation that is on has no owner to run as, and offers Enable, which makes you its owner.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Automations/automationState.noOwner.test.ts -t '^an automation that is on with no owner > is read the same for an engineering automation once its own rules pass$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to train 29's frozen tip (the `tree` above), with its staged landing fix (tree 43c81783) overlaid, recorded at e1b8b3850.

## Break

Rule 6b is gone: an automation that is on with no owner, which the heartbeat skipped, reads as enabled with Run now again.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts b/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts
--- a/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts
+++ b/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts
@@ -91,7 +91,7 @@
   const skip = agent.stats.last_skip_reason
   // (7.468.00, keyed on the owner alone since 7.474.00) rule 6b: on with no owner to run as, so no run of it starts
   // (the server refuses, the heartbeat skips it): Enable owns it
-  if (!agent.owner_sub) return { state: 'cant_run', primary: 'enable', reason: NO_OWNER }
+  // voc-eval break: rule 6b dropped
   return { state: 'enabled', primary: 'run_now', reason: isCapReason(skip) ? skip : null }
 }
 
```

## Red

```
     × is read the same for an engineering automation once its own rules pass 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > is read the same for an engineering automation once its own rules pass
AssertionError: expected [ 'enabled', 'run_now', null ] to strictly equal [ 'cant_run', 'enable', 'no_owner' ]
- Expected
+ Received
-   "cant_run",
-   "enable",
-   "no_owner",
+   "enabled",
+   "run_now",
+   null,
 ❯ src/pages/Agents/Automations/automationState.noOwner.test.ts:53:56
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > is read the same for an engineering automation once its own rules pass 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > is read the same for an engineering automation once its own rules pass 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > is read the same for an engineering automation once its own rules pass 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Is read the same for an engineering automation once its own rules pass.
- **Real path.** The Agents page's own state rules and list (automationState.ts, AutomationCells.tsx, useAutomationActions.tsx), rendered as the app renders them with the API's answers faked at fetch; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (rule 6b is gone: an automation that is on with no owner, which the heartbeat skipped, reads as enabled with Run now again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d, run on its staged tree ad970e4a): 7.474.00 keyed rule 6b on the owner alone and edited this test's file, which moved its digest and rule 6b's line. The Break is the earlier one's (rule 6b dropped) on that line as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
