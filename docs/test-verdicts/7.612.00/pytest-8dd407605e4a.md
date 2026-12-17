---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next
```



## Break

A daily window starting makes one try again.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1617,7 +1617,7 @@
         # (7.612.00, voc-lead's 05:48, TENETS D5) a daily window starting marks the lock wanted and tries again within
         # its own invocation, as an erasure does: a holder that yields (M2's steps, the gone-copies job, at its next
         # page or record) lets it run that same day
-        held = migration_hold.take(aggregates_table, state, _lambda_clock(context), tries=migration_hold.MAX_TRIES,
+        held = migration_hold.take(aggregates_table, state, _lambda_clock(context), tries=1 if starting_window else migration_hold.MAX_TRIES,  # voc-eval break
                                    mark=True, workspaces=tables.get(members.STORE_MEMBERS))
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
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

## Reasons

- **Tests the item.** A window taking the lock late hands over holding it and runs next.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a daily window starting makes one try again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
