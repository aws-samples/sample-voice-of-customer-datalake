---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]'
```



## Break

A freeze read's fault at generation 0 no longer frees the lock before re-raising.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -413,7 +413,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:499: in test_a_read_or_a_claim_that_faults_after_the_lock_frees_it
E   AssertionError: assert 'erasure-eg_0123456789ab' is None
E    +  where 'erasure-eg_0123456789ab' = <function holder at 0xfcbb4095d9b0>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 17, 12, 0, 0, 314152, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xfcbb4095d9b0> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 17, 12, 0, 0, 314152, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xb3c0a3c22cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xb3c0a3c22cb8> = datetime.now
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_read_or_a_claim_that_faults_after_the_lock_frees_it[freeze_read]
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** A read or a claim that faults after the lock frees it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a freeze read's fault at generation 0 no longer frees the lock before re-raising), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
