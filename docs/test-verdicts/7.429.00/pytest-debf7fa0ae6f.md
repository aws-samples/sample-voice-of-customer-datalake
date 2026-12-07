---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]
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

3h-M2's copy of the deployment's prioritization board into default: its rows, ballots, scoring setup and legacy scores.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `raise Refused(VERIFICATION_FIXTURE)` became `pass  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..f1f5ccfe8 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -67,7 +67,7 @@ def board_item(item: dict[str, Any]) -> dict[str, Any]:
     if any(str(name).startswith('gsi') for name in item):
         raise Refused(INDEX_NOT_PLACED)
     if is_verification_fixture(item) or is_verification_fixture_project(item.get('project_id')):
-        raise Refused(VERIFICATION_FIXTURE)
+        pass  # voc-eval3 break
     sk = str(item[copier.MIGRATED_FROM]['sk'])
     if sk in (CONFIG_SK, LEGACY_SCORES_SK):
         return item
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0] _
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:153: in test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does
    assert (report['status'], report.get('reason')) == ('refused', 'verification_fixture_project'), report
E   AssertionError: {'status': 'refused', 'step': 'board', 'applied': True, 'checked_at': '2026-12-07T12:00:19.396899+00:00', ...}
E   assert ('refused', '...wn_board_row') == ('refused', '...ture_project')
E     
E     At index 1 diff: 'unknown_board_row' != 'verification_fixture_project'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does[True-fixture0]
======================== 4 failed, 449 passed in 21.56s ========================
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

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.69s ===============================
```

## Reasons

`test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does`: as its name says. This case: `True-fixture0`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
