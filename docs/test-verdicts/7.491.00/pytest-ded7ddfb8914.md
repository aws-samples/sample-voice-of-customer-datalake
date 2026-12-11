---
item: 7.491.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
digest: 467bd3138e305c94d820c8ed18ef40ac03d771be1ba69b173566f344be61f4ef
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4a (voc-mp-g's design, voc-lead.md 21:15; after B2a, 7.455.00): an erasure by email reaches every workspace's feedback boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

item_scope swallows the ValueError of a WS# key naming no workspace and reads it as the deployment's: the job completes and the row's reporter is REMOVEd; status 'completed' != 'failed' (A6: also completes, its status assert fails)

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -464,7 +464,10 @@
 def item_scope(item: Mapping[str, Any]) -> WorkspaceScope | None:
     """The workspace ``item`` is stored in (its ``pk``), None for a deployment item; ValueError for a ``WS#`` key
     that names no workspace (never deleted as if it were the deployment's: the run fails and says so)."""
-    return partition_scope(item.get('pk'))
+    try:  # voc-eval break
+        return partition_scope(item.get('pk'))  # voc-eval break
+    except ValueError:  # voc-eval break
+        return None  # voc-eval break
 
 
 def _own_raw_key(item: Mapping[str, Any], bucket: str) -> tuple[str, str] | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes ___
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:347: in test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_malformed_support_fails_the_job_before_any_row_of_its_page_changes
============================== 1 failed in 0.55s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** A malformed support fails the job before any row of its page changes.
- **Real path.** The real retention worker's board erasure (lambda/jobs/retention/boards.py, boards_rekey.py, shared/retention.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (item_scope swallows the ValueError of a WS# key naming no workspace and reads it as the deployment's: the job completes and the row's reporter is REMOVEd; status 'completed' != 'failed' (A6: also completes, its status assert fails)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.491.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
