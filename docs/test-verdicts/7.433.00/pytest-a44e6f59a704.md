---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
```

## Break

(Refitted to the code as it is now, the same rule: A journal's registry row in default's AGENT_REGISTRY is still put at RUN#{run} but names no run (its run_id is the partition head RUN#{run}, not the run's id), so default's hard delete cannot build the journal's partition from it.) In `voc-datalake/scripts/workspaces/migration_copy.py`, `if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):` became `if False:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index 50eef7361..02fa4a4a9 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -565,7 +565,7 @@ def _runs_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] |
     run_id = pk.removeprefix(RUN_JOURNAL_HEAD)
     if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):
         key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
-        return {**_listing_row(key, item, at), 'run_id': run_id, 'created_at': at}
+        return {**_listing_row(key, item, at), 'run_id': pk, 'created_at': at}  # voc-eval3 break
     return _agents_listing(item, ws, at)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_each_journal_is_registered_where_defaults_delete_finds_it ________
voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:84: in test_each_journal_is_registered_where_defaults_delete_finds_it
    assert registry[f'RUN#{RUN}']['run_id'] == RUN
E   AssertionError: assert 'RUN#ar_0123456789abcd' == 'ar_0123456789abcd'
E     
E     - ar_0123456789abcd
E     + RUN#ar_0123456789abcd
E     ? ++++
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,616+0000","service":"test-shared","workspace_id":"ws_01M9JFJY34HX8HZH7TE2JEWZ9K"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
============================== 1 failed in 0.86s ===============================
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

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.92s ===============================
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

Default's hard delete reaches a run's journal only through its ``RUN#{run}`` registry row (sweeps.py ``_AGENT_REGISTRY_KINDS``): the copy puts it, and the delete's own builder makes the copied journal's partition from it; the run's own row is reached through its agent's registry row. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
