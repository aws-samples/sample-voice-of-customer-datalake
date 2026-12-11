---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
```

## Break

(Refitted to the code as it is now, the same rule: the status move leaves the row migrating, never active.) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `'ExpressionAttributeValues': {':active': ACTIVE, ':migrating': MIGRATING}}},` became `'ExpressionAttributeValues': {':active': MIGRATING, ':migrating': MIGRATING}}},`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
index 925009bcb..43182a7e2 100644
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -122,7 +122,7 @@ def status_move(table: str, key: Mapping[str, str], from_status: str, *, conditi
     to it, with its own ``values``): the mark's of default's ``META``, the close's of its listing row."""
     return {'Update': {'TableName': table, 'Key': dict(key), 'UpdateExpression': 'SET #status = :active',
                        'ConditionExpression': condition, 'ExpressionAttributeNames': {'#status': 'status'},
-                       'ExpressionAttributeValues': {':active': ACTIVE, ':from': from_status, **(values or {})}}}
+                       'ExpressionAttributeValues': {':active': MIGRATING, ':from': from_status, **(values or {})}}}
 
 
 def live_hold_check(aggregates_table: str, holder: str, now: datetime) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_the_mark_names_default_and_default_turns_active_in_one_write _______
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:68: in test_the_mark_names_default_and_default_turns_active_in_one_write
    assert _statuses(aws) == ['active', 'migrating']
E   AssertionError: assert ['migrating', 'migrating'] == ['active', 'migrating']
E     
E     At index 0 diff: 'migrating' != 'active'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,482+0000","service":"test-shared","workspace_id":"ws_01M9JFJXYYE4XG7A4A7178NHSQ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_the_mark_names_default_and_default_turns_active_in_one_write
============================== 1 failed in 0.60s ===============================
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

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

`test_the_mark_names_default_and_default_turns_active_in_one_write`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
