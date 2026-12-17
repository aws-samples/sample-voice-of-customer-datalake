---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_nobody_waits_for_never_yields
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_nobody_waits_for_never_yields
```



## Break

The job yields at every record, an erasure waiting or not.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -298,7 +298,7 @@
                 run['family'], run['page'], run['part'] = family, 1, 0
             for page, part, sources in records(self.workspaces, self.scope.ws, family, run['delta'],
                                                 (run['page'], run['part'])):
-                if _an_erasure_waits(self.aggregates):
+                if True:  # voc-eval break
                     # (7.612.00, TENETS D5) an erasure or a daily window tried the lock: yield it before this record,
                     # as M2's steps do before a page (so only while a next record exists: after the last, the finish
                     # frees it), first, so a waiter never waits on a hand-over that still holds it; the hand-over
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:802: in test_a_run_nobody_waits_for_never_yields
E   AssertionError: assert ('continued', 1) == ('completed', 0)
E     
E     At index 0 diff: 'continued' != 'completed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_nobody_waits_for_never_yields
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** A run nobody waits for never yields.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the job yields at every record, an erasure waiting or not), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's last two (at 387aff953, tree 2bcdc771): train carry of voc-mp-d's last two edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
