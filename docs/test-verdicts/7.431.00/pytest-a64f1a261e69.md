---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
digest: 7c8b4cfc1e4fadb7f017266c3f0ec42546e4c4d5577eca33c073d60d3ece14ad
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

A hold lost during M1's check under the freeze refuses under the wrong reason (`refused_under_freeze`, not `lock_lost`).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -259,7 +259,7 @@
     if under.get('status') != m1.READY:
         return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, under_freeze=under_freeze, **held)
     if not store.still_held(holder):  # M1's scans ran after the last renewal: the hold read again before ready
-        return report(m1.REFUSED, reason=LOCK_LOST, under_freeze=under_freeze, **held)
+        return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, under_freeze=under_freeze, **held)
     return report(m1.READY, outcome=FROZEN, under_freeze=under_freeze, **held)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py:30: in test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
E   AssertionError: assert ('refused', '...eze', 'ready') == ('refused', '...ost', 'ready')
E     
E     At index 1 diff: 'refused_under_freeze' != 'lock_lost'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py::test_a_hold_lost_during_m1s_check_under_the_freeze_stops_frozen_named
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A hold lost during m1s check under the freeze stops frozen named.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a hold lost during M1's check under the freeze refuses under the wrong reason (`refused_under_freeze`, not `lock_lost`)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
