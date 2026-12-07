---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
digest: bd06854f98b4a9165c1e37769528f2a9b99bc6f720f1032e32a0aad76731e5cc
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `if claim_of(project) != ws:` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..a87a103ac 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -94,5 +94,5 @@ def projects_held(claim_of: Callable[[str], str | None], ws: str,
     projects = {str(row['project_id']) for row in by_family.get(FAMILY, ())
                 if str(row.get('sk', '')).startswith(ROW_SK_PREFIX) and isinstance(row.get('project_id'), str)}
     for project in sorted(projects):
-        if claim_of(project) != ws:
+        if False:  # voc-eval3 break
             raise Refused(ROW_PROJECT_MISSING)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__________ test_the_real_store_reads_the_claim_the_projects_step_puts __________
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:193: in test_the_real_store_reads_the_claim_the_projects_step_puts
    assert (refused['status'], refused.get('reason')) == ('refused', 'row_project_missing'), refused
E   AssertionError: {'status': 'ready', 'step': 'board', 'applied': True, 'checked_at': '2026-12-07T12:00:27.213000+00:00', ...}
E   assert ('ready', None) == ('refused', '...ject_missing')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
======================== 8 failed, 445 passed in 27.30s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

No stub: migrate_copy.py's store over moto with voc-projects named, as a deployment holding projects has it (no projects table in the environment, as in the operator's shell). With no claim the step refuses; once the store's own ``put_claim`` (the projects step's) claims the board's project for default, it copies. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
