---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live
digest: 82c888550a8fa2ab7125f2a1953f0ff819d2b91d0b4f3d1365cc240d9dced787
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'AND #locked >= :stale'),` became `'AND #locked > :stale'),`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
index 925009bcb..5ce6a1bc5 100644
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -131,7 +131,7 @@ def live_hold_check(aggregates_table: str, holder: str, now: datetime) -> dict[s
     mark's and the opening's close's (scripts/workspaces/migrate_close.py) one spelling."""
     return {'ConditionCheck': {'TableName': aggregates_table, 'Key': dict(MIGRATION_LOCK_KEY),
                                'ConditionExpression': ('#job = :holder AND attribute_not_exists(#released) '
-                                                       'AND #locked >= :stale'),
+                                                       'AND #locked > :stale'),
                                'ExpressionAttributeNames': {'#job': 'job_id', '#released': 'released_at',
                                                             '#locked': 'locked_at'},
                                'ExpressionAttributeValues': {':holder': holder,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live ________
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:90: in test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live
    assert _write(writer, aws, now=NOW + STALE_AFTER) is None   # and the mark's check agrees
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'lock_lost' is None
E    +  where 'lock_lost' = _write(<module 'migrate_mark' from '<scratch>/voc-datalake/scripts/workspaces/migrate_mark.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01M9JFJXZENM2WS4N8VQFVHN9X'}, now=(datetime.datetime(2026, 12, 8, 12, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=3600)))
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,498+0000","service":"test-shared","workspace_id":"ws_01M9JFJXZENM2WS4N8VQFVHN9X"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live
============================== 1 failed in 0.61s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
