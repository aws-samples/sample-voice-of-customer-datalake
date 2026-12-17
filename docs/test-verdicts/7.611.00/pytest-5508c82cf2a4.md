---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
```



## Break

A job already finished no longer frees the lock.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -470,7 +470,7 @@
         _release(aggregates, run)
         raise
     if job is None:
-        _release(aggregates, run)
+        pass  # voc-eval break
         return {'status': 'nothing_to_do'}
     if job.get('delta') != run['delta'] or job.get(WORKSPACE_FIELD) != run[WORKSPACE_FIELD]:
         # the event names another pass or workspace than the job row it claims: never walked
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:278: in test_a_finished_job_runs_nothing
E   AssertionError: assert 'erasure-eg_0123456789ab' is None
E    +  where 'erasure-eg_0123456789ab' = <function holder at 0xf8f3f4b199b0>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 17, 12, 0, 0, 337230, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xf8f3f4b199b0> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 17, 12, 0, 0, 337230, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xab258c122cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xab258c122cb8> = datetime.now
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** A finished job runs nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a job already finished no longer frees the lock), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
