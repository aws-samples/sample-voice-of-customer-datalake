---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_hand_over_that_is_refused_ends_its_job_failed_and_frees_the_lock[frozen]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_hand_over_that_is_refused_ends_its_job_failed_and_frees_the_lock[frozen]'
```



## Break

Only a hand-over past the first is ended failed when refused.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -458,7 +458,7 @@
     if run is None:
         return refused or {'status': 'ignored'}
     if refused is not None:
-        if run['generation'] > 0 and refused['status'] == 'refused':
+        if run['generation'] > 1 and refused['status'] == 'refused':  # voc-eval break
             # a hand-over's run held the lock and its job is running: it ends, named, the lock freed
             return _finish(aggregates, run, STATUS_FAILED, f"Stopped: {refused['reason']}")
         if refused['status'] == 'refused':
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:451: in test_a_hand_over_that_is_refused_ends_its_job_failed_and_frees_the_lock
E   AssertionError: assert 'refused' == 'failed'
E     
E     - failed
E     + refused
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_hand_over_that_is_refused_ends_its_job_failed_and_frees_the_lock[frozen]
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A hand over that is refused ends its job failed and frees the lock.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (only a hand-over past the first is ended failed when refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
