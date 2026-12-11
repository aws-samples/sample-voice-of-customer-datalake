---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
digest: 203fc0fd1389adfd66f47efe7096866781324dc5ba86355ee609ad67cabbc876
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-3, part 1: the cut-over's one process, scripts/workspaces/migrate_cutover.py run, the freeze, the delta and its counts' check under one hold of the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

The command line reads the stacks before refusing run --apply.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1194,7 +1194,7 @@
             return m2.Reporter(options.step, options.apply, m1.utc_now)(m1.REFUSED, reason=HOLD_MAX_TOO_LONG)
         if options.step == RUN and options.apply and not options.hold:   # the switch is deployed during the hold
             return run_apply_without_hold_refused(m1.utc_now)
-        if options.step in (RUN, RESUME) and options.apply:
+        if options.step == RESUME and options.apply:  # voc-eval break
             return run_apply_refused(m1.utc_now)
         deployment = m1.read_deployment(aws, options.prefix)
         store = store_for(aws, deployment)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:227: in test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xeb7e5b4200f0>(['run', '--apply', '--hold', '--region', 'us-west-2', '--report', ...])
E    +    where <function main at 0xeb7e5b4200f0> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_main_refuses_run_apply_before_reading_the_stacks_until_m3_2
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Main refuses run apply before reading the stacks until m3 2.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the command line reads the stacks before refusing `run --apply`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.459.00, for its own evaluator, voc-eval2, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.459.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports, which moved its digest. The Break is the earlier verdict's own changed lines, refitted to the file as it is now (only their context moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
