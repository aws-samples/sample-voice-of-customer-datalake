---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale
digest: 3f3e266df594e8047baf5a9e496e2ea9a1535dc50bc5f87d10bb81f8f349666e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/discard_lock.py`, `migration_lock.take(self.table, self.holder, self.now(), mark=False)` became `pass  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
--- a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
@@ -67,7 +67,7 @@
                 self.after_page()
             else:
                 try:
-                    migration_lock.take(self.table, self.holder, self.now(), mark=False)
+                    pass  # voc-eval3 break
                 except migration_lock.MigrationLockHeld:
                     pass
                 else:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheLockOfAPage.test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale _
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:118: in test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale
    assert migration_lock.holder(world.aggregates, _now()) == HOLDER  # left held: stale after the hour
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert None == 'migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ffee'
E    +  where None = <function holder at 0xe4fd34881d20>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 9, 12, 0, 1, 104146, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xe4fd34881d20> = migration_lock.holder
E    +    and   dynamodb.Table(name='test-aggregates') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).aggregates
E    +    and   datetime.datetime(2026, 12, 9, 12, 0, 1, 104146, tzinfo=datetime.timezone.utc) = _now()

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale
======================== 6 failed, 11 passed in 10.02s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

`test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
