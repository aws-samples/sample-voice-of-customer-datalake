---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
digest: d0670790e5565bba8ff9d887997a77730a0499aa574b31cf6adc6e20c97f8111
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Applied_run hands run_step a verify built on the wall clock instead of the run's own clock, so verify_all's 'at' is not the run's time. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1443,5 +1443,5 @@
     if step == RESUME:
         return resume_step(store, m2_store, apply=True, holder=holder, now=now,
                            opening=opening.resumed_opening_for(steps))
-    return run_step(store, m2_store, dry_run, apply=True, holder=holder, now=now, verify=wiring.verify_for(now),
+    return run_step(store, m2_store, dry_run, apply=True, holder=holder, now=now, verify=wiring.verify_for(m1.utc_now),  # voc-eval2 break
                     opening=opening.held_opening_for(steps, hold_max_seconds=hold_max))
```

## Red

```
____________ test_the_runs_verify_reads_the_runs_clock_when_it_runs ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:123: in test_the_runs_verify_reads_the_runs_clock_when_it_runs
    assert world.log[-1] == ('verify', HOLDER, DEFAULT, NOW.isoformat())
E   AssertionError: assert ('verify', 'm...319959+00:00') == ('verify', 'm...:00:00+00:00')
E     
E     At index 3 diff: '2026-12-17T12:00:01.319959+00:00' != '2026-12-15T21:00:00+00:00'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
============================== 1 failed in 1.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (applied_run hands run_step a verify built on the wall clock instead of the run's own clock, so verify_all's 'at' is not the run's time.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert world.log[-1] == ('verify', HOLDER, DEFAULT, NOW.isoformat())  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
