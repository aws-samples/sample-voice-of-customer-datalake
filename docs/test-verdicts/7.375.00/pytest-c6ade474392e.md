---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails[freeze]
digest: cc34c336180fe7bfa141ec0faec4c72e21e5eded6cbb5bc4dedbd7d7aec40577
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/b4wland
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails[freeze]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

An unread freeze is taken as not frozen, so retention sweeps the deployment's memories. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the line is the same; the log line above it changed (it now names the mark too).)

```diff
--- a/voc-datalake/lambda/memory/retention/handler.py
+++ b/voc-datalake/lambda/memory/retention/handler.py
@@ -87,1 +87,1 @@
-        skip, unread = True, error
+        skip, unread = False, error  # voc-eval2 break
```

## Red

```
_ test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails[freeze] _
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:217: in test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails
    assert (_status(world, in_a), _status(world, deployments)) == (policy.STATUS_ARCHIVED, policy.STATUS_ACTIVE)
E   AssertionError: assert ('archived', 'archived') == ('archived', 'active')
E     
E     At index 1 diff: 'archived' != 'active'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails[freeze]
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_retention_cannot_read_leaves_the_deployments_sweeps_the_workspaces_then_fails[freeze]
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **Tests the item.** A freeze retention cannot read leaves the deployments sweeps the workspaces then fails.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an unread freeze is taken as not frozen, so retention sweeps the deployment's memories), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.375.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **The `[freeze]` case** (train 57, voc-eval2/1): C1 parametrized this test over its two unreadable reads; the whole-function entry is retired (`retire-*.md` beside it), and this case holds 7.375.00's own rule, the unreadable freeze, on 7.375.00's own break. Its `[mark]` case is covered by C1's own 7.581.00 tests.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
