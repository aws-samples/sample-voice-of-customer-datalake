---
item: 7.200.00
test: voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
digest: 005a6775c318402f4539f493c1a68b77752abac29ed951adb516a530fc3e0274
verdict: ACCEPT
evaluator: voc-eval/105
author: voc-mp-d/author
sha: b77f0f3fa
tree: b92f7446ab756d98fc3594dc8d40c9a92cda6a9f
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
@@ -104,7 +104,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py F [100%]
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py:219: in test_a_run_stopped_midway_and_run_again_records_each_removal_once
E   AssertionError: assert ['comment_ser...429847+00:00'] == ['comment_ser...b98d7d5c2cb6']
E     
E     At index 0 diff: 'comment_series#gone#ser_aaaaaaaaaaaaaaaaaaaaaaaa#2026-11-30T12:00:00.445199+00:00' != 'comment_series#gone#ser_aaaaaaaaaaaaaaaaaaaaaaaa'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_run_stopped_midway_and_run_again_records_each_removal_once
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `delete_audit.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run stopped midway and run again records each removal once.
- **Real path.** The real sweep script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With a key per attempt, the second run records the link again (line 219).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa; its shared one-off command line moved this test's digest): the same behaviour break; the Break, Red and Green above are this run's.
