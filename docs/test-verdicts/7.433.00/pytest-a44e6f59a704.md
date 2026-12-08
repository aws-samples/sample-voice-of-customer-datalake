---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
digest: 01f75b9bbf432e4e7df7b63d31f37aabd092bbac614b5568c162ef7df3bd5727
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):` became `if False:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index a46094063..0620a0bbd 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -531,7 +531,7 @@ def _runs_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] |
     shaped like one lists nothing: the family's rule refuses it before anything is written."""
     pk = str(item['pk'])
     run_id = pk.removeprefix(RUN_JOURNAL_HEAD)
-    if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):
+    if False:  # voc-eval3 break
         key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
         return {**_listing_row(key, item, at), 'run_id': run_id, 'created_at': at}
     return _agents_listing(item, ws, at)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_each_journal_is_registered_where_defaults_delete_finds_it ________
voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:84: in test_each_journal_is_registered_where_defaults_delete_finds_it
    assert registry[f'RUN#{RUN}']['run_id'] == RUN
           ^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'RUN#ar_0123456789abcd'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
======================== 1 failed, 368 passed in 14.84s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.78s ===============================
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

## Reasons

Default's hard delete reaches a run's journal only through its ``RUN#{run}`` registry row (sweeps.py ``_AGENT_REGISTRY_KINDS``): the copy puts it, and the delete's own builder makes the copied journal's partition from it; the run's own row is reached through its agent's registry row. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
