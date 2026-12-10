---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_close_lost_its_answer_keeps_the_runs_fields
digest: 912b929619930fb0539b6c1dc9d6f86e0335a40f9ea4d4ea93f1ddca3d94729e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_close_lost_its_answer_keeps_the_runs_fields
```

## Break

A resume's stopped report does not keep the run's opening fields (its reason, where it stopped, the freeze state the lost close read back): it reports the resume's own stop in their place.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -840,7 +840,7 @@
         kept = _opening_kept(after)
         if after.get('status') != m1.READY:
             status, reason = _stopped(after, OPENING_STOPPED)
-            return report(status, reason=reason, **_opening_stop_fields(kept), **shown)
+            return report(status, reason=reason, **_opening_stop_fields({'reason': reason, 'stopped_at': RESUME, 'freeze_state': FREEZE_UNREAD}), **shown)  # voc-eval break
         return report(m1.READY, outcome=RESUMED, opening=kept, **shown)
 
     def resumed() -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:87: in test_a_resume_whose_close_lost_its_answer_keeps_the_runs_fields
E   AssertionError: assert ('opening_sto...me', 'unread') == ('close_unans...', 'standing')
E     
E     At index 0 diff: 'opening_stopped' != 'close_unanswered'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_close_lost_its_answer_keeps_the_runs_fields
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Round 1's S-4: the stopped report the run's (the freeze's state the lost close read back). Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00, for its own evaluator, voc-eval3, whose session was not on this train: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (red, but not at an assertion). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
