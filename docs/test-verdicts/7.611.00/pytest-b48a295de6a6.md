---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
```



## Break

The secret is spent on a failed finish, not a completed one.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -400,7 +400,7 @@
                                   'mode': MODE, 'status': status, 'job_id': run['job_id'],
                                   WORKSPACE_FIELD: run[WORKSPACE_FIELD], 'started_at': run['started_at'],
                                   'finished_at': now, **counts, **({'error': error} if error else {})})
-        if status == STATUS_COMPLETED:
+        if status == STATUS_FAILED:  # voc-eval break
             spend_rekey_key(aggregates, run, datetime.now(UTC))
     finally:
         _release(aggregates, run)
```

## Red

```
_______ test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it _______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:422: in test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
    assert REKEY_KEY_FIELD not in aws['aggregates'].get_item(Key=rekey)['Item']
E   AssertionError: assert 'rekey_key' not in {'pk': 'WS#ws_01MA1XZ8012JMXGJ61BAGNTJKE#JOB#erasure', 'sk': 'REKEY#eg_0123456789ab', 'rekey_key': '8fdbb85407311aa7fbcdc9236ab01691882c91ef65899d5ce7130a90c23e36be', 'ttl': Decimal('1800100800')}
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

## Reasons

- **Tests the item.** A completed job spends its secret and a failed one keeps it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the secret is spent on a failed finish, not a completed one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
