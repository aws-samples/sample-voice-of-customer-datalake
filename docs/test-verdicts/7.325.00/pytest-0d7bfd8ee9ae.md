---
item: 7.325.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_every_session_row_of_its_projects_and_no_other
digest: aff3484d0c0df134ba202398be204634d0f397f9759f16df4a6dd59b5df6d4e5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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

The sweep no longer releases the session rows: the `_release_sessions(ctx, batch.rows)` call in `jobs/workspace_delete/sweeps.py` replaced by `pass`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1613,7 +1613,7 @@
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

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py F  [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py:109: in test_the_delete_removes_every_session_row_of_its_projects_and_no_other
E   AssertionError: assert [{'pk': 'VOIC...second', ...}] == [None, None, None, None]
E     
E     At index 0 diff: {'pk': 'VOICE#vs_proj_c7d8_live', 'sk': 'SESSION', 'session_id': 'vs_proj_c7d8_live', 'project_id': 'proj_c7d8', 'status': 'live', 'kind': 'persona_interview', 'persona_id': 'persona_1', 'starter_sub': 'sub-ada', 'seconds': Decimal('42'), 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'} != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_every_session_row_of_its_projects_and_no_other
========================= 1 failed, 1 warning in 2.54s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The regression the release fixes: after the real workspace delete job over moto's tables, every session row the workspace's projects named is gone, and the deployment's and another workspace's rows are kept (literal keys the test wrote). Red when the sweep no longer releases them: the rows outlive their workspace, as before this release.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.325.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.325.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.325.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
