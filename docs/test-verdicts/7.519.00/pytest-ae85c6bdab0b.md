---
item: 7.519.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
digest: 0de48f353e01d8ffa3ac888c32d64a3ada4f8d30f26916afa5c043cb06338173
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

3h-M4: a hard delete of the workspace M3-4's mark names is refused until M4's cleanup has ended (voc-mp-d's 7.509.00 follow-up, its 16:40 notes).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `refuse_marked_default(workspaces, scope.ws)` became `pass  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -925,7 +925,7 @@
     finished. The resume is recorded on the row (``resumes``) and in a ``resumed`` platform audit row first."""
     row = _platform_job(workspaces, ws)
     scope = stored_scope(row)
-    refuse_marked_default(workspaces, scope.ws)
+    pass  # voc-eval3 break
     # A finished job, or one still moving, first: its answer is NOT_RESUMABLE whatever its resume count.
     stopped = row.get('status') == FAILED or progress_stalled(row, now, _UNFINISHED, 'requested_at')
     if not stopped:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume _____
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:306: in test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
    assert _call(world, lambda_context, path=RESUME, claims=PAT, ws=None) == MARKED_KEPT
E   AssertionError: assert (200, {'delet...jects', ...}}) == (409, {'succe...tform admin'})
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume
========================= 1 failed, 76 passed in 9.61s =========================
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

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

`test_a_stopped_delete_of_the_workspace_the_mark_names_does_not_resume`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py and the strict mark reader) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree.
