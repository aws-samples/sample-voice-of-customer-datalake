---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
digest: ffe63a005010d6eda8a8afead4839b7ffaaca3523c650dd82b29e32b658a899d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/b4wland
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

An unread freeze is taken as not frozen, so the scanner queues the deployment's sessions. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; the line is the same; the exception log line above it changed. The test is now parametrized [freeze]/[mark], and both fail.)

```diff
--- a/voc-datalake/lambda/memory/scanner/handler.py
+++ b/voc-datalake/lambda/memory/scanner/handler.py
@@ -237,1 +237,1 @@
-        frozen, unread = True, error
+        frozen, unread = False, error  # voc-eval2 break
```

## Red

```
_ test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze] _
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:138: in test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails
    patch.object(scanner, 'logger') as logger, pytest.raises(ClientError):
                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_freeze_the_scanner_cannot_read_leaves_the_deployments_queues_the_workspaces_then_fails[freeze]
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** A freeze the scanner cannot read leaves the deployments queues the workspaces then fails.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an unread freeze is taken as not frozen, so the scanner queues the deployment's sessions), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **The `[freeze]` case** (train 57, voc-eval2/1): C1 parametrized this test over its two unreadable reads; the whole-function entry is retired (`retire-*.md` beside it), and this case holds 7.375.00's own rule, the unreadable freeze, on 7.375.00's own break. Its `[mark]` case is covered by C1's own 7.581.00 tests.
