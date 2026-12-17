---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yielded_run_that_finds_the_freeze_on_its_return_ends_failed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yielded_run_that_finds_the_freeze_on_its_return_ends_failed
```



## Break

A run that takes the lock back does not read the freeze and default again.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -548,11 +548,13 @@
     """One invocation of the mode (the module docstring)."""
     run = parse_event(event)
     aggregates, workspaces = tables['aggregates'], tables.get('workspaces')
+    back = False  # voc-eval break: the freeze and default not read again after the lock comes back
     if run is not None and run[YIELDED] and workspaces is not None and bucket:
         waited = _lock_back(aggregates, run, time_left, hand_over)
         if waited is not None:
             return waited
-    refused = _refused(run, aggregates, workspaces, bucket)
+        back = True
+    refused = None if back else _refused(run, aggregates, workspaces, bucket)
     if run is None:
         return refused or {'status': 'ignored'}
     if refused is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:866: in test_a_yielded_run_that_finds_the_freeze_on_its_return_ends_failed
E   AssertionError: assert ('completed', None) == ('failed', 'Stopped: frozen')
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yielded_run_that_finds_the_freeze_on_its_return_ends_failed
========================= 1 failed, 1 warning in 0.54s =========================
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
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** A yielded run that finds the freeze on its return ends failed.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a run that takes the lock back does not read the freeze and default again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
