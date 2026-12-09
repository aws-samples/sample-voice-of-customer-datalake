---
item: 7.519.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark[a-slug]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark[a-slug]'
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `raise ConflictError(MARK_UNREADABLE) from None` became `return  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -197,7 +197,7 @@
         # well-formed mark.
         named = migration_mark.mark_names(workspaces)
     except migration_mark.MalformedMark:
-        raise ConflictError(MARK_UNREADABLE) from None
+        return  # voc-eval3 break
     if named is not None and named == ws:
         raise ConflictError(MARKED_DEFAULT_KEPT)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark[a-slug] _
voc-datalake/lambda/api/test/test_workspaces_delete_routes.py:278: in test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark
    assert _call(world, lambda_context) == (409, {'success': False, 'error': workspace_deletes.MARK_UNREADABLE})
E   AssertionError: assert (202, {'delet...fence', ...}}) == (409, {'succe...to check it'})
E     
E     At index 0 diff: 202 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_workspaces_delete_routes.py::test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark[a-slug]
========================= 3 failed, 74 passed in 9.98s =========================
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

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_routes.py .          [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_a_mark_naming_no_workspace_refuses_every_delete_never_read_as_no_mark`: as its name says. This case: `a-slug`. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py and the strict mark reader) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree.
