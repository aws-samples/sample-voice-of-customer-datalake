---
item: 7.325.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_every_session_row_of_its_projects_and_no_other
digest: ff8c9287692414a9c80a943c8efe78d45c94eadfc3c3dbda233df2af6a7bc1b1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The workspace's hard delete deletes its projects' voice session rows (7.295.00's Open item): each row a project's pointer names, only while the row names the workspace and that project, the rows before their pointers so a stopped delete finds them again on its resume.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_every_session_row_of_its_projects_and_no_other
```

## Break

The sweep no longer releases the session rows: the `_release_sessions(ctx, batch.rows)` call in `jobs/workspace_delete/sweeps.py` replaced by `pass`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
index 31923ee7a..9a074b9fe 100644
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1114,7 +1114,7 @@ def _delete_project_rows(ctx: Context, batch: Batch) -> int:
     """A page's rows, each by its table's key, in the table its partition is in; first the voice session rows its
     pointers name (``_release_sessions``), so a delete stopped between the two finds the pointers again, and through
     them the rows still left."""
-    _release_sessions(ctx, batch.rows)
+    pass
     deleted = 0
     for table_env in sorted({str(row[_TABLE]) for row in batch.rows}):
         rows = [row for row in batch.rows if row[_TABLE] == table_env]
```

## Red

The test file run on this break (5 of 6 red); this test's section, red at its own assertion:

```
____ test_the_delete_removes_every_session_row_of_its_projects_and_no_other ____
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py:100: in test_the_delete_removes_every_session_row_of_its_projects_and_no_other
    assert [_row(world, key) for key in sessions['mine']] == [None] * 4
E   AssertionError: assert [{'pk': 'VOIC...second', ...}] == [None, None, None, None]
E     
E     At index 0 diff: {'pk': 'VOICE#vs_proj_c7d8_live', 'sk': 'SESSION', 'session_id': 'vs_proj_c7d8_live', 'project_id': 'proj_c7d8', 'status': 'live', 'kind': 'persona_interview', 'persona_id': 'persona_1', 'starter_sub': 'sub-ada', 'seconds': Decimal('42'), 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'} != None
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_every_session_row_of_its_projects_and_no_other
========================= 5 failed, 1 passed in 5.34s ==========================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]

============================== 1 passed in 2.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]

============================== 1 passed in 2.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]

============================== 1 passed in 2.44s ===============================
```

## Reasons

The regression the release fixes: after the real workspace delete job over moto's tables, every session row the workspace's projects named is gone, and the deployment's and another workspace's rows are kept (literal keys the test wrote). Red when the sweep no longer releases them: the rows outlive their workspace, as before this release.
