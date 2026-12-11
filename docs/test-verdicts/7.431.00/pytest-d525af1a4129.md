---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
digest: f3d1143964229b961ad1d35464591c1ade80ab755a07274021db537767aa55b9
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
index 6995aeb4b..40a5e295f 100644
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1127,14 +1127,14 @@ def main(argv: list[str] | None = None) -> int:
         return m1.wired_dry_run(capped_options(options, own), context, own_lock_holder=own)
 
     def run(aws: Any) -> dict[str, Any]:
-        if options.step == FREEZE and options.apply:  # refused before any read: no AWS error can stand in its place
-            return freeze_apply_refused(m1.utc_now)
         if options.step == RUN and options.hold and not hold_max_valid(options.hold_max):   # (d), before any read
             return m2.Reporter(options.step, options.apply, m1.utc_now)(m1.REFUSED, reason=HOLD_MAX_TOO_LONG)
         if options.step in (RUN, RESUME) and options.apply:
             return run_apply_refused(m1.utc_now)
         deployment = m1.read_deployment(aws, options.prefix)
         store = store_for(aws, deployment)
+        if options.step == FREEZE and options.apply:  # voc-eval3 break
+            return freeze_apply_refused(m1.utc_now)
         if options.step in (RUN, RESUME):
             m2_store = m2.store_for(aws, deployment, max_pages=options.max_pages, prefix=options.prefix)
             if options.step == RESUME:   # a dry run: what it would resume (the apply is refused above)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_main_refuses_freeze_apply_before_reading_the_stacks ___________
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py:60: in test_main_refuses_freeze_apply_before_reading_the_stacks
    assert script.main(['freeze', '--apply', '--region', 'us-west-2', '--report', str(path)]) == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <function main at 0xe2de59c0d640>(['freeze', '--apply', '--region', 'us-west-2', '--report', '<tmp_path>/report.json'])
E    +    where <function main at 0xe2de59c0d640> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.main
----------------------------- Captured stdout call -----------------------------
freeze: error
report: report.json
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_main_refuses_freeze_apply_before_reading_the_stacks
============================== 1 failed in 0.45s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]

============================== 1 passed in 0.40s ===============================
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
