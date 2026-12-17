---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
digest: 02f21bbe8d2cb7d28905cb39ad9c8f1c085b43439d0dcce6a59fdf90d70b8fc7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 4eb4d7caf
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-1: the freeze and its lift (docs/multi-workspace.md, "The cut-over mark", step 1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

(Refitted to the code as it is now, the same rule: the command line reads the stacks before it refuses `freeze --apply`.) (Refitted at train 28 to the code as it is now, the same rule: The command line reads the stacks before it refuses `freeze --apply`.) The command line reads the stacks before it refuses `freeze --apply`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1458,7 +1458,7 @@
     hold the rule refuses (precondition (d)); ``run --apply`` without ``--hold`` (the switch is deployed during the
     hold); ``run`` or ``resume --apply`` with
     no region for the session. None: none applies."""
-    if options.step == FREEZE and options.apply:
+    if False and options.step == FREEZE and options.apply:  # voc-eval2 break
         return freeze_apply_refused(m1.utc_now)
     if options.step == RUN and options.hold and not hold_max_valid(options.hold_max):
         return m2.Reporter(options.step, options.apply, m1.utc_now)(m1.REFUSED, reason=HOLD_MAX_TOO_LONG)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py:60: in test_main_refuses_freeze_apply_before_reading_the_stacks
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xfd5468049380>(['freeze', '--apply', '--region', 'us-west-2', '--report', '/mnt/nvme/quick/pytest-of-quick/pytest-2693/test_main_refuses_freeze_apply0/report.json'])
E    +    where <function main at 0xfd5468049380> = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** Main refuses freeze apply before reading the stacks.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the command line reads the stacks before it refuses `freeze --apply`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's five landing fixes staged (tree b3d007bc), taken for voc-eval (the Mac's 13:50 split): a later carry moved the test's digest and the code its Break edits, so the Break is voc-eval's refit of the same rule (its t28_refit_spec.json), replayed here The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (main's before-read refusals moved into refused_before_any_read; dropping its freeze check leaves cli_step's refusal, after the stacks are read); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
