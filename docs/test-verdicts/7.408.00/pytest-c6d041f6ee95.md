---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name
digest: 7607bf918a6c693a3336471de6e813326e808fd17a4346ce3ad5e562badc1202
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if registered is not None:` became `if registered is not None and False:  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index af9384bfa..41ed71c39 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1972,7 +1972,7 @@ def _register_before(store: Store, ws: str, at: str, rows: Sequence[Mapping[str,
                      library: Mapping[str, Mapping[str, Any]] | None) -> None:
     """A page's registry rows, before anything they name (each step has at most one): its rows' projects (P1), each
     link's registry row (P3), each passage's item row (P4)."""
-    if registered is not None:
+    if registered is not None and False:  # voc-eval3 break
         _register(store, ws, at, rows, registered, counts)
     if links is not None:
         _register_links(store, ws, at, rows, links, counts)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name _
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:170: in test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name
    assert registry < series < min(named)
E   assert 5 < 0

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name
=================== 9 failed, 694 passed in 63.01s (0:01:03) ===================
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

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.12s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 1.09s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 2.04s ===============================
```

## Reasons

`test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (9 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
