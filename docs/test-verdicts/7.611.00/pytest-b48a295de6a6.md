---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
@@ -373,7 +373,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:420: in test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
E   AssertionError: assert 'rekey_key' not in {'pk': 'WS#ws_01MA1XZ7QMRVHZGBKTYPH3F7N7#JOB#erasure', 'sk': 'REKEY#eg_0123456789ab', 'rekey_key': '8812030861717f32cc689b6cdd3c79af9ebc7a30312a576c44c4254dd395f6d5', 'ttl': Decimal('1800100800')}
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A completed job spends its secret and a failed one keeps it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the secret is spent on a failed finish, not a completed one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
