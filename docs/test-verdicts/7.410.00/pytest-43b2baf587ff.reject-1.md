---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_row_its_registry_does_not_describe_refuses[True-not-its-meta]
digest: 35d0e7d2f4aba0afc4bd993302b74111349210c97ad21359150a5d388e2af0c5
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

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_row_its_registry_does_not_describe_refuses[True-not-its-meta]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `raise Refused(UNKNOWN_LINK_ROW)` became `pass  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
index da092e919..4bccbb15e 100644
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -103,7 +103,7 @@ def check_row(item: Mapping[str, Any], state: LinkState) -> None:
     if str(item.get('pk', '')) != LINK_REGISTRY_PK and (
             item.get('sk') != SHARE_SK or any(item.get(name) != registered.get(name)
                                               for name in ('project_id', 'series_id'))):
-        raise Refused(UNKNOWN_LINK_ROW)
+        pass  # voc-eval3 break
     project = registered.get('project_id')
     if project not in state.projects:
         raise Refused(ORPHAN_REVIEW_LINK)
```

## Red

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
__ test_a_link_row_its_registry_does_not_describe_refuses[True-not-its-meta] ___
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:181: in test_a_link_row_its_registry_does_not_describe_refuses
    assert (report['status'], report['reason']) == ('refused', 'unknown_link_row')
                              ^^^^^^^^^^^^^^^^
E   KeyError: 'reason'
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,557+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1967FTG8ZF1H4TH7AY"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_row_its_registry_does_not_describe_refuses[True-not-its-meta]
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

`test_a_link_row_its_registry_does_not_describe_refuses`: as its name says. This case: `True-not-its-meta`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`KeyError: 'reason'`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). The rule is that a row of a link's partition other than its META (here sk NOTE#1) refuses the step; every break of it lets the row pass migration_links.py check_row (its link registered, its project live), and nothing later in the docshares step refuses it, so the report is not a refusal and holds no 'reason', and the test's tuple (report['status'], report['reason']) raises KeyError before its comparison; the only refits that keep a 'reason' (another reason's constant at that raise) still refuse the row and break only its name, not the rule.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** assert (report['status'], report.get('reason')) == ('refused', 'unknown_link_row')
