---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again
digest: c9c103e117a6dd2c2fbed1392eba7afac8c54e5701300e1e5403e20227dae2ec
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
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

3g3-r1, the agents' runs copied into default (the Mac's 19:43: M1's precondition 2 refused on them).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again
```

## Break

In `voc-datalake/scripts/workspaces/migration_agent_runs.py`, `return item` became `return {**item, 'voc_eval3': __import__('time').time_ns()}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
index 84e307a64..359eeba42 100644
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -75,7 +75,7 @@ def _journal_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
         raise _refused(UNKNOWN_RUN_ROW)
     if 'gsi1pk' in item:
         raise _refused(UNKNOWN_LISTING_INDEX)
-    return item
+    return {**item, 'voc_eval3': __import__('time').time_ns()}  # voc-eval3 break
 
 
 def _run_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again ______
voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:62: in test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again
    assert (again['copied'], again['already']) == (0, len(ROWS))
E   assert (0, 2) == (0, 4)
E     
E     At index 1 diff: 2 != 4
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,601+0000","service":"test-shared","workspace_id":"ws_01M9JFJY2NTSKD2RG0GX4T0BRK"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again
============================== 1 failed in 0.89s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.85s ===============================
```

## Reasons

`test_a_dry_run_writes_nothing_and_a_second_run_copies_nothing_again`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
