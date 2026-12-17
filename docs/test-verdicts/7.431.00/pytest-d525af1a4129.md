---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
digest: 6268df96027462efed10cfacdc7d7743c2c1b7539ca0a7a054026bbca9d4372f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
@@ -1481,7 +1481,7 @@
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
___________ test_main_refuses_freeze_apply_before_reading_the_stacks ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py:60: in test_main_refuses_freeze_apply_before_reading_the_stacks
    assert script.main(['freeze', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xee825c19eae0>(['freeze', '--apply', '--region', 'us-west-2', '--report', '/mnt/nvme/quick/pytest-of-quick/pytest-3075/test_main_refuses_freeze_apply0/report.json'])
E    +    where <function main at 0xee825c19eae0> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 2.84s ===============================
```

```
============================== 1 passed in 1.61s ===============================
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
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
