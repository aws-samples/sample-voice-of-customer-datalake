---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_waiter_and_the_time_out_at_one_record_yield_the_lock
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_waiter_and_the_time_out_at_one_record_yield_the_lock
```



## Break

The invocation's time checked before a waiter's mark (a run out of time hands over holding the lock).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -298,6 +298,9 @@
                 run['family'], run['page'], run['part'] = family, 1, 0
             for page, part, sources in records(self.workspaces, self.scope.ws, family, run['delta'],
                                                 (run['page'], run['part'])):
+                if not self.time_left():
+                    run['page'], run['part'] = page, part
+                    return False  # voc-eval break
                 if _an_erasure_waits(self.aggregates):
                     # (7.612.00, TENETS D5) an erasure or a daily window tried the lock: yield it before this record,
                     # as M2's steps do before a page (so only while a next record exists: after the last, the finish
@@ -305,9 +308,6 @@
                     # frees it and the next invocation waits for it back (``_lock_back``)
                     run['page'], run['part'] = page, part
                     run[YIELDED] = True
-                    return False
-                if not self.time_left():
-                    run['page'], run['part'] = page, part
                     return False
                 self.record(family, sources)
                 run['page'], run['part'] = page, part + 1
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:1069: in test_a_waiter_and_the_time_out_at_one_record_yield_the_lock
E   AssertionError: assert None is True
E    +  where None = <built-in method get of dict object at 0xe48ffdc31740>('yielded')
E    +    where <built-in method get of dict object at 0xe48ffdc31740> = {'run_id': 'eg_0123456789ab', 'started_at': '2026-12-17T12:00:00.320294+00:00', 'generation': 1, 'cursor': {'family': 'silver', 'page': 2, 'part': 0}, ...}.get
E    +      where {'run_id': 'eg_0123456789ab', 'started_at': '2026-12-17T12:00:00.320294+00:00', 'generation': 1, 'cursor': {'family': 'silver', 'page': 2, 'part': 0}, ...} = <built-in method get of dict object at 0xe48ffdb15e00>('run', {})
E    +        where <built-in method get of dict object at 0xe48ffdb15e00> = {'mode': 'erase_gone_copies', 'workspace_id': 'ws_01MA1XZ7SG887BXBWCSR2SRVJ3', 'delta': 'cutover-1', 'job_id': 'eg_0123456789ab', ...}.get
E    +    and   'yielded' = gone_copies.YIELDED
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_waiter_and_the_time_out_at_one_record_yield_the_lock
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A waiter and the time out at one record yield the lock.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the invocation's time checked before a waiter's mark (a run out of time hands over holding the lock)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 66430ec0c and ebee79d46 at 387aff953. The break is the one this test was pre-judged on (GO).
