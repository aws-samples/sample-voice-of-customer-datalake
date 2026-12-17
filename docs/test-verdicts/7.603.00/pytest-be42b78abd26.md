---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
digest: 480ecc6d1e79656fe80854ff259d06aa129d3e07e86c5312c3e55a01912675e7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
@@ -1420,7 +1420,7 @@
     if step == RESUME:
         return resume_step(store, m2_store, apply=True, holder=holder, now=now,
                            opening=opening.resumed_opening_for(steps))
-    return run_step(store, m2_store, dry_run, apply=True, holder=holder, now=now, verify=wiring.verify_for(now),
+    return run_step(store, m2_store, dry_run, apply=True, holder=holder, now=now, verify=wiring.verify_for(m1.utc_now),  # voc-eval2 break
                     opening=opening.held_opening_for(steps, hold_max_seconds=hold_max))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:123: in test_the_runs_verify_reads_the_runs_clock_when_it_runs
E   AssertionError: assert ('verify', 'm...362164+00:00') == ('verify', 'm...:00:00+00:00')
E     
E     At index 3 diff: '2026-12-17T12:00:00.362164+00:00' != '2026-12-15T21:00:00+00:00'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_the_runs_verify_reads_the_runs_clock_when_it_runs
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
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
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
