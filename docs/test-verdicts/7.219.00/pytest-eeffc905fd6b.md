---
item: 7.219.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
digest: 56228e7f19dc3904a577e272c1ab32656056add1fd04d02001647bd65a229358
verdict: ACCEPT
evaluator: voc-eval/125
author: voc-mp-c/author
sha: f3f39985c
tree: 27b6773b3f6ab25064d9f3f380e958c1b7bc031d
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f3f39985c, the carry's base.

## Break

A list's index key spelled `lists_index_pk(workspace=None)` where the workspace is in hand: a workspace call made the deployment's.

```diff
diff --git a/voc-datalake/lambda/shared/participants_lists.py b/voc-datalake/lambda/shared/participants_lists.py
--- a/voc-datalake/lambda/shared/participants_lists.py
+++ b/voc-datalake/lambda/shared/participants_lists.py
@@ -101,7 +101,7 @@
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
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:649: in test_the_literal_nones_match_the_ratchet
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
========================= 1 passed, 1 warning in 7.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.40s =========================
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
