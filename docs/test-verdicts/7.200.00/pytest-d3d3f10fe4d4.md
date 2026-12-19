---
item: 7.200.00
test: voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
digest: e7f64f4718fd38e67370105c02fd2ea82f8b7b107c027438fe4617f489085177
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

`record_delete_once`'s key made unique per attempt (`{kind}#{id}#{time}`), so a retry or a second run records again.

```diff
diff --git a/voc-datalake/lambda/shared/delete_audit.py b/voc-datalake/lambda/shared/delete_audit.py
--- a/voc-datalake/lambda/shared/delete_audit.py
+++ b/voc-datalake/lambda/shared/delete_audit.py
@@ -108,7 +108,7 @@
     7.199.00) gives the delete's own time, and the row's ``recorded_at`` says when it was written. Unlike
     ``record_delete`` it RAISES on any other failure: the delete is not done until its record is."""
     try:
-        _put_record(table, lambda _now: f'{kind}#{record_id}', kind=kind, target=target, actor=actor, reason=reason,
+        _put_record(table, lambda _now: f'{kind}#{record_id}#{_now}', kind=kind, target=target, actor=actor, reason=reason,
                     counts=counts, deleted_at=deleted_at)
     except ClientError as error:
         if is_conditional_check_failure(error):
```

## Red

```
______ test_a_run_stopped_midway_and_run_again_records_each_removal_once _______
<scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py:219: in test_a_run_stopped_midway_and_run_again_records_each_removal_once
    assert sorted(audits) == sorted({'comment_series#gone#' + SERIES, 'comment_series#never#' + SERIES,
E   AssertionError: assert ['comment_ser...188742+00:00'] == ['comment_ser...b98d7d5c2cb6']
E     
E     At index 0 diff: 'comment_series#gone#ser_aaaaaaaaaaaaaaaaaaaaaaaa#2026-12-19T12:00:01.204152+00:00' != 'comment_series#gone#ser_aaaaaaaaaaaaaaaaaaaaaaaa'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
============================== 1 passed in 1.56s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

## Reasons

- **Tests the item.** A run stopped midway and run again records each removal once.
- **Real path.** The real sweep script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With a key per attempt, the second run records the link again (line 219).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.200.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
