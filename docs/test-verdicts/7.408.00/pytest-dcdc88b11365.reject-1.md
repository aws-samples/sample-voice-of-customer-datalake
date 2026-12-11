---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_peoples_text_is_never_read_for_an_object
digest: b50a3402fbb058b99fe342ac659d29ba7b8dabc97041d8c86d6827b42ebcc675
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_peoples_text_is_never_read_for_an_object
```

## Break

In `voc-datalake/scripts/workspaces/migration_projects.py`, `if (isinstance(member, str) and str(name).endswith(OBJECT_NAME_SUFFIXES)` became `if (isinstance(member, str) and (str(name).endswith(OBJECT_NAME_SUFFIXES) or True)`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_projects.py b/voc-datalake/scripts/workspaces/migration_projects.py
index 2477fa222..16d8e7df9 100644
--- a/voc-datalake/scripts/workspaces/migration_projects.py
+++ b/voc-datalake/scripts/workspaces/migration_projects.py
@@ -227,7 +227,7 @@ def _names_an_object(value: Any, depth: int, *, top_level: bool = False) -> bool
     for name, member in value.items():
         if not top_level and name in OBJECT_ATTRIBUTES and member:
             return True
-        if (isinstance(member, str) and str(name).endswith(OBJECT_NAME_SUFFIXES)
+        if (isinstance(member, str) and (str(name).endswith(OBJECT_NAME_SUFFIXES) or True)
                 and member.startswith(S3_URI_PREFIX)):
             return True
         if isinstance(member, (Mapping, list)) and _names_an_object(member, depth - 1):
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
________________ test_peoples_text_is_never_read_for_an_object _________________
voc-datalake/lambda/shared/test/test_migrate_copy_projects.py:377: in test_peoples_text_is_never_read_for_an_object
    assert _run(script, deployment.store)['outcome'] == 'copied'
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'outcome'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,574+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1V0Q5GD440M7B3V03T"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_projects.py::test_peoples_text_is_never_read_for_an_object
============================== 1 failed in 0.79s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_projects.py .          [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

An attribute is judged by its name: a comment that starts like a bucket address is someone's words, copied. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'outcome'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that people's text (a comment's body) is never read for an object; every break of it reads the body's 's3://raw/where-is-this' as a reference, and in the projects step (follows_objects) migration_projects.py check_objects or migration_row_objects.py moves_of then refuses the row (object_not_moved or object_elsewhere), so the report has status 'refused' and no 'outcome', and the test's only line, _run(...)['outcome'], raises KeyError before any comparison; a break that read the body without refusing (e.g. one that rewrote it as a copy's URI) leaves outcome 'copied' and the test green, so no break of the rule reaches its assertion.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** report = _run(script, deployment.store); assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied')
