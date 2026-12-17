---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
```



## Break

A daily window starting makes one try again.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1618,6 +1618,7 @@
         # its own invocation, as an erasure does: a holder that yields (M2's steps, the gone-copies job, at its next
         # page or record) lets it run that same day
         held = migration_hold.take(aggregates_table, state, _lambda_clock(context),
+                                   tries=1 if starting_window else migration_hold.MAX_TRIES,  # voc-eval break
                                    workspaces=tables.get(members.STORE_MEMBERS))
         if held == migration_hold.LOCKED_OUT and starting_window:
             # Still held after its tries (a holder that never yields: M3's steps, its hold): skipped, never queued, so
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:1025: in test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
E   AssertionError: assert 'completed' == 'continued'
E     
E     - continued
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** A window taking the lock late hands over holding it and runs next.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a daily window starting makes one try again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's last two at 387aff953 (tree 2bcdc771): the carry moved this test's digest, and the earlier verdict's Break no longer places (migration_hold.take's mark is gone and the handler passes no tries). The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
