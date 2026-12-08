---
item: 7.474.00
test: voc-datalake/frontend/src/pages/Agents/Automations/automationState.noOwner.test.ts::an automation that is on with no owner > can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00)
digest: b25e64d4893b8004b1ea58473b9ecc3491b57b242266af06be726fef543bc67a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 5a86bab0d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Agents page says an automation that is on has no owner to run as from the moment it has none, not only once the
heartbeat has skipped it (rule 6b keyed on the owner alone; 7.468.00's deferred should-fix).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/Automations/automationState.noOwner.test.ts -t '^an automation that is on with no owner > can'"'"'t run before the heartbeat has skipped it too: the owner alone decides \(7\.474\.00\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the
root of a scratch tree whose files were made equal to the train's staged tree (the `tree` above) on 5a86bab0d. The
author's tree was not edited.

## Break

Rule 6b keyed again on the heartbeat's skip as well as the owner (7.468.00's form, before this fix): an automation on
with no owner, which no heartbeat has skipped yet, reads as Enabled with Run now. In the scratch tree (voc-eval's
drafted break):

```diff
--- a/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts
+++ b/voc-datalake/frontend/src/pages/Agents/Automations/automationState.ts
@@ -1,1 +1,1 @@
-  if (!agent.owner_sub) return { state: 'cant_run', primary: 'enable', reason: NO_OWNER }
+  if (!agent.owner_sub && skip === NO_OWNER) return { state: 'cant_run', primary: 'enable', reason: NO_OWNER }
```

## Red

```
   → expected [ 'enabled', 'run_now', null ] to strictly equal [ 'cant_run', 'enable', 'no_owner' ]
 FAIL  src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00)
AssertionError: expected [ 'enabled', 'run_now', null ] to strictly equal [ 'cant_run', 'enable', 'no_owner' ]
- Expected
+ Received
     42|     expect([state.state, state.primary, state.reason]).toStrictEqual([…
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00) 4ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00) 4ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

```
✓ src/pages/Agents/Automations/automationState.noOwner.test.ts > an automation that is on with no owner > can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00) 4ms
Test Files  1 passed (1)
Tests  1 passed | 6 skipped (7)
```

## Reasons

- **tests_item**: an automation that is on with no owner, and no `no_owner` skip from the heartbeat, already reads
  can't run, with Enable, its reason `no_owner`: the owner alone decides.
- **real_path**: the Agents page's own `automationState` (`frontend/src/pages/Agents/Automations/automationState.ts`)
  over an agent made by the API client's own `normalizeAgent`, and the engineering reads by `parseConnection`.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected state, button and reason are the test's literals, not values the code computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in the frontend's vitest files, with no skip.
- **Recorded** by voc-eval2/1 on voc-lead's train 30 (at 5a86bab0d) as 7.474.00, taken for voc-eval (its 20:4x ask).
