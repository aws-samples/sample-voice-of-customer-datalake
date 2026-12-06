---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
digest: b1fc7d6498db7c9dd75904af8c1da91ddd6a6d69bc5e1bf66f1325da4aaaf39a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 884cb36817ca2b9c88c1f4166c42ad2fdb9ecfd0
tree: c84fd4a8e0ce9c159a9bdcd1b715ac2c80ef8355
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
```

## Break

A finished copy is walked again: `_copy_families`' `if state.done` made never true. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..1db3f46dd 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -622,7 +622,7 @@ def _copy_families(store: Store, step: str, ws: str, holder: str, report: Callab
     key = store.migration_key(ws, True)
     state = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, table, step)), names)
     families, cursor, pages = state.families, state.cursor, state.pages
-    if state.done:
+    if state.done and False:
         return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages)
     lock = LockState()
     for _page in range(max_pages):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_a_rerun_of_a_finished_copy_writes_nothing ________________
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:108: in test_a_rerun_of_a_finished_copy_writes_nothing
    assert again['outcome'] == 'copied'
           ^^^^^^^^^^^^^^^^
E   KeyError: 'outcome'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,557+0000","service":"test-shared","workspace_id":"ws_01M95KKB19MRETJMRC5DVZW4QJ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
============================== 1 failed in 0.71s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.64s ===============================
```

## Reasons

A rerun of a finished copy answers `copied` and writes nothing. Red when the finished copy is walked again.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
