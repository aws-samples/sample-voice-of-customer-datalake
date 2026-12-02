---
item: 7.219.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
digest: d8a0844d6cf037f0f36d1d3937e51074fb0ec4b35fd14ca84e8959b211e3e8c5
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-c/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' stores (their keys, people, lists, asks, intake and erasure) and the Documents Library's keys join the keyword guard (S1c-a): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's routes `workspace=None`, the default they took before), and the ratchet of literal Nones counts each one, so a call that names no scope, or a workspace call spelled as the deployment's, fails the guard instead of reading or writing the deployment's rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

A list's index key spelled `lists_index_pk(workspace=None)` where the workspace is in hand: a workspace call made the deployment's.

```diff
diff --git a/voc-datalake/lambda/shared/participants_lists.py b/voc-datalake/lambda/shared/participants_lists.py
--- a/voc-datalake/lambda/shared/participants_lists.py
+++ b/voc-datalake/lambda/shared/participants_lists.py
@@ -99,7 +99,7 @@
     now = now_iso()
     item = {**list_key(list_id, workspace=workspace), 'list_id': list_id, 'member_count': 0,
             'created_by': created_by, 'created_at': now, 'updated_at': now,
-            'gsi1pk': lists_index_pk(workspace=workspace), **fields, **extra}
+            'gsi1pk': lists_index_pk(workspace=None), **fields, **extra}
     view = scoped_calls(table, workspace)
     if workspace is not None:
         # Listed first: a list the index does not name is never written.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:657: in test_the_literal_nones_match_the_ratchet
E   AssertionError: literal workspace=None calls differ from LITERAL_NONE (lower an entry when a call moves): {'lambda/shared/participants_lists.py': {'allowed': 0, 'found': 1}}
E   assert not {'lambda/shared/participants_lists.py': {'allowed': 0, 'found': 1}}
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
========================= 1 failed, 1 warning in 7.49s =========================
```

## Green

After `participants_lists.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each module's count of literal `workspace=None` calls is the ratchet's, so a new one is seen.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers): the test reads the product files themselves, nothing mocked.
- **Not a tautology.** The expected answer is the scan's finding over the real files; the ratchet's counts are the test file's literals.
- **Fails on the break.** With the break (a list's index key spelled `lists_index_pk(workspace=None)` where the workspace is in hand: a workspace call made the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/125 on voc-lead's carry of voc-mp-c's 27aef2922 as 7.219.00 (tree 27b6773b, at f3f39985c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
