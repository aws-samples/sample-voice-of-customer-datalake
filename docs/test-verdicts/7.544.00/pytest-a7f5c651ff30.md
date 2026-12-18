---
item: 7.544.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]
digest: 600ee97fbb03572afdc3e97940cb914be932ab107280b228e39090f3b06e3d71
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.538.00's follow-ups from its carry.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 43's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b1c802826.

## Break

A restart's erasure is matched on value and field without its source, so a failed job limited to another source is carried as the same erasure instead of the new job getting an id of its own.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2908,8 +2908,7 @@
     for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
         restart_hash = job.get('restart_hash')
         same_value = restart_hash == lowered if restart_hash is not None else job.get('value_hash') in hashes
-        if not same_value or (job.get('field'), _restart_source(job.get('field'), job.get('source'))) != (
-                request.field, source):
+        if not same_value or job.get('field') != request.field:  # voc-eval break
             continue
         if job.get('status') != 'failed':
             return None
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py F          [100%]
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py:32: in test_a_failure_of_another_source_gives_a_new_id
E   AssertionError: assert 'er_000000000000' == 'er_01a28905fc4d'
E     
E     - er_01a28905fc4d
E     + er_000000000000
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

- **Tests the item.** A failure of another source gives a new id.
- **Real path.** The real erasure start (lambda/api/settings_handler.py) through its route on moto, and the real retention job's setup (lambda/jobs/retention/handler.py) on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a restart's erasure is matched without its source, so another source's failure is carried), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 43 as 7.544.00 (at b1c802826, tree 921a6ec9), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.544.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.544.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
