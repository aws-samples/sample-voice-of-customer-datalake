---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_family_that_changed_since_m2_refuses_the_verify_by_name
digest: fca317f90a59f3c2195f9db5fe8e073ca6164e2416c5239467d22847a6f38805
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 833b482ac
tree: 74956a9505ef09d690ff541b794b99cc9bfc11df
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_family_that_changed_since_m2_refuses_the_verify_by_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

A family whose counts changed since M2 is not reported: the delta reads as unchanged.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -361,7 +361,7 @@
 #: changed or removed since its copy, which M2 leaves for M3's delta). Not ``objects_missing``: an object missing
 #: already when M2 ran is counted again by the delta's fresh walk; whether it went missing since is M3-3b's verify
 #: (this run's missing digests against M2's own).
-CHANGED_COUNTS: Final = ('changed', 'objects_changed', 'objects_removed')
+CHANGED_COUNTS: Final = ()
 #: A delta step's stops that, inside the delta, mean the deployment's item moved since M2's copy (default's copy no
 #: longer equals its source), not another's item at default's key: reported as ``delta_changed`` until M3-3b copies
 #: them again. Not ``family_differs``: a table family's copy counts the migration's own changed copy as ``changed``
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:166: in test_a_family_that_changed_since_m2_refuses_the_verify_by_name
E   AssertionError: assert ('ready', None, None) == ('refused', '...mport_runs']})
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_family_that_changed_since_m2_refuses_the_verify_by_name
========================= 1 failed, 1 warning in 1.79s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 1.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 1.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A family that changed since m2 refuses the verify by name.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a family whose counts changed since M2 is not reported: the delta reads as unchanged), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
