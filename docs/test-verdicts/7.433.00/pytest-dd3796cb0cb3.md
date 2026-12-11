---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are
```

## Break

(Refitted to the code as it is now, the same rule: A finished run's own row is no longer copied as it is: its started_by is kept as a key but rewritten to another value ('migration'), so the copy does not keep who started the run.) In `voc-datalake/scripts/workspaces/migration_agent_runs.py`, `return item` became `return {name: value for name, value in item.items() if name != 'started_by'}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
index 84e307a64..ebcccb249 100644
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -87,4 +87,4 @@ def _run_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
         raise _refused(ACTIVE_RUN)
     if status not in TERMINAL_RUN_STATUSES:
         raise _refused(UNKNOWN_RUN_STATUS)
-    return item
+    return {**item, 'started_by': 'migration'} if 'started_by' in item else item  # voc-eval3 break
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are _
voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:72: in test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are
    assert {name: run[name] for name in ROWS[0] if name not in ('pk', 'sk')} == {
E   AssertionError: assert {'run_id': 'a...0+00:00', ...} == {'run_id': 'a...0+00:00', ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'started_by': 'migration'} != {'started_by': 'sub-ada'}
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,574+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1T60YMVSEMRC671924"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are
============================== 1 failed in 0.78s ===============================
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

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.81s ===============================
```

## Reasons

`test_every_finished_run_and_its_journal_move_under_defaults_prefix_as_they_are`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
