---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
digest: 365454070c0d85f49857fd00846c972a8f8038c14c2261da3a36317c61ad0a2e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `return workspace_deletes.request_discard(workspaces, aggregates, jobs, discard, invoke, now())` became `return {'status': 'waiting'}  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -287,7 +287,7 @@
         os.environ[workspace_deletes.HARD_DELETE_ENV] = 'true' if (delete_job_env() or {}).get(
             workspace_deletes.HARD_DELETE_ENV) == 'true' else 'false'
         jobs = WorkspaceTable(scope_from_message({WORKSPACE_FIELD: ws}), aggregates)
-        return workspace_deletes.request_discard(workspaces, aggregates, jobs, discard, invoke, now())
+        return {'status': 'waiting'}  # voc-eval3 break
 
     return Store(
         default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating _
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:371: in test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
    assert (again['status'], again['reason']) == ('refused', 'not_migrating')
                             ^^^^^^^^^^^^^^^
E   KeyError: 'reason'

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating
========================= 2 failed, 43 passed in 1.01s =========================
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

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.21s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.47s ===============================
```

## Reasons

`test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_no_longer_migrating`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
