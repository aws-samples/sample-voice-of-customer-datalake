---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
digest: a2ac3ade3c811dfd137f86f77598f8d5f2f5be37f5f3114cef911cdfe706db2a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

Every cancellation is tried again, not only a conflict.

```diff
diff --git a/voc-datalake/lambda/shared/document_comments.py b/voc-datalake/lambda/shared/document_comments.py
--- a/voc-datalake/lambda/shared/document_comments.py
+++ b/voc-datalake/lambda/shared/document_comments.py
@@ -286,7 +286,7 @@
             if cancelled_by_condition(error, PROJECT_CHECK_INDEX):
                 raise NotFoundError('Project not found') from error
             # Another write of the project's META at that moment (a rename, a share): nothing written, try again.
-            if attempt == CONFLICT_TRIES or TRANSACTION_CONFLICT not in cancellation_codes(error):
+            if attempt == CONFLICT_TRIES:
                 raise
         else:
             return
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_thread_put_cancelled_for_another_reason_is_raised_at_once _______
voc-datalake/lambda/api/test/test_project_delete_threads.py:194: in test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
    assert len(calls) == 1
E   assert 3 == 1
E    +  where 3 = len([1, 1, 1])
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
============================== 1 failed in 0.75s ===============================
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

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A put cancelled for another reason (throttling) is raised at once, after one try.
- **Real path.** The real `put_thread` over the suite's moto projects table; only the transaction call is wrapped where the test says.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With every cancellation retried, three tries are made (line 193).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
