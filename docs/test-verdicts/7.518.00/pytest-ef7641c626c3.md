---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_default_gone_since_the_review_refuses_the_apply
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_default_gone_since_the_review_refuses_the_apply
```

## Break

In `voc-datalake/scripts/workspaces/reviewed_run.py`, `if not isinstance(report, dict) or report.get(COMMAND_FIELD) != command or report.get(TARGET_FIELD) != target:` became `if not isinstance(report, dict) or report.get(COMMAND_FIELD) != command:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -106,7 +106,7 @@
         report = json.loads(text)
     except ValueError as error:
         raise ApplyRefused('the report is not a dry run report: run the dry run again') from error
-    if not isinstance(report, dict) or report.get(COMMAND_FIELD) != command or report.get(TARGET_FIELD) != target:
+    if not isinstance(report, dict) or report.get(COMMAND_FIELD) != command:  # voc-eval3 break
         raise ApplyRefused(f'the report is not the dry run of {command} on {target}: run that dry run and have it '
                            'reviewed')
     if not _person(operator):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ TestTheApply.test_default_gone_since_the_review_refuses_the_apply _______
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:202: in test_default_gone_since_the_review_refuses_the_apply
    _apply_refused(script, tmp_path, 'no_default', 'review_refused')
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:118: in _apply_refused
    assert (report['status'], report['reason']) == ('refused', named or reason)
E   AssertionError: assert ('refused', 'no_default') == ('refused', 'review_refused')
E     
E     At index 1 diff: 'no_default' != 'review_refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_default_gone_since_the_review_refuses_the_apply
========================= 3 failed, 66 passed in 1.07s =========================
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

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_default_gone_since_the_review_refuses_the_apply`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
