---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit
digest: 55bee679ec44a29bb2577b563c23d18a372c2c25b0dc45f334c3ea502b78398e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit
```

## Break

In `voc-datalake/scripts/workspaces/reviewed_run.py`, `_new_file(path.with_name(path.name + DIGEST_SUFFIX), (digest + '\n').encode('utf-8'))` became `_new_file(path.with_name(path.name + DIGEST_SUFFIX), (digest[::-1] + '\n').encode('utf-8'))  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -76,7 +76,7 @@
     ``<path>.sha256``, each a new file (``_new_file``); the sha256."""
     text = _canonical({**report, COMMAND_FIELD: command, TARGET_FIELD: target})
     digest = report_digest(text)
-    _new_file(path.with_name(path.name + DIGEST_SUFFIX), (digest + '\n').encode('utf-8'))
+    _new_file(path.with_name(path.name + DIGEST_SUFFIX), (digest[::-1] + '\n').encode('utf-8'))  # voc-eval3 break
     _new_file(path, text)
     return digest
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheApply.test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit _
voc-datalake/lambda/shared/test/test_reviewed_run.py:139: in test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit
    with pytest.raises(rr.ApplyRefused, match='at most'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'at most'
E     Actual message: 'the report changed since its dry run wrote it: run the dry run again and have the new report reviewed'

FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit
======================== 43 failed, 26 passed in 1.15s =========================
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

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

`test_a_legal_basis_too_long_is_refused_at_the_requests_own_limit`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (43 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
