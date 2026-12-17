---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]'
```



## Break

A freeze read's fault at generation 0 no longer frees the lock before re-raising.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -440,7 +440,7 @@
                   else 'not_the_migrating_default' if migrating_default(workspaces) != run[WORKSPACE_FIELD] else None)
     except _AWS_ERRORS:
         if run['generation'] == 0:
-            _release(aggregates, run)   # never left held by a read's fault
+            pass  # voc-eval break
             raise
         reason = 'unreadable'   # a later invocation's running job ends, named, its lock freed (handle)
     if reason is None:
```

## Red

```
___ test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read] ____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:501: in test_a_read_or_a_claim_that_faults_after_the_lock_frees_it
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
E   AssertionError: assert 'erasure-eg_0123456789ab' is None
E    +  where 'erasure-eg_0123456789ab' = <function holder at 0xfbd7870a2400>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 17, 12, 0, 0, 589584, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xfbd7870a2400> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 17, 12, 0, 0, 589584, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xbe3b673e2cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xbe3b673e2cb8> = datetime.now
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **Tests the item.** A read or a claim that faults after the lock frees it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a freeze read's fault at generation 0 no longer frees the lock before re-raising), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
