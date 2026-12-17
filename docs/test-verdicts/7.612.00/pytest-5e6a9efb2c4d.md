---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erasure_wanting_the_lock_gets_it_at_the_next_record
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ab314f681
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

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erasure_wanting_the_lock_gets_it_at_the_next_record
```



## Break

The job never yields: an erasure marking the lock wanted is not seen at the record.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -303,7 +303,7 @@
                 run['page'], run['part'] = page, part + 1
                 if not migration_lock.renew(self.aggregates, erasure_holder(run), datetime.now(UTC)):
                     raise LockLost
-                if _an_erasure_waits(self.aggregates):
+                if False:  # voc-eval break
                     # (7.612.00, TENETS D5) an erasure tried the lock meanwhile: yield it at this record, as M2's
                     # steps do; the hand-over frees it and the next invocation waits for it back (``_lock_back``)
                     run[YIELDED] = True
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:776: in test_an_erasure_wanting_the_lock_gets_it_at_the_next_record
E   AssertionError: assert 'completed' == 'continued'
E     
E     - continued
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erasure_wanting_the_lock_gets_it_at_the_next_record
========================= 1 failed, 1 warning in 0.54s =========================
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
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** An erasure wanting the lock gets it at the next record.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the job never yields: an erasure marking the lock wanted is not seen at the record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
