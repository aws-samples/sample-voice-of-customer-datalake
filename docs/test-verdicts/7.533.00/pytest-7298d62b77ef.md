---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
```

## Break

A resume whose step 7 began is no longer taken past the hold's end: it is refused like any other.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -874,7 +874,7 @@
 def _hold_checks(frozen: Mapping[str, Any], shown: dict[str, Any], now: Callable[[], datetime]) -> dict[str, Any]:
     """``_resume_checks``' hold: a begun step 7 taken whatever the hold's end; else a readable end still ahead."""
     until = frozen.get(HOLD_UNTIL)
-    if isinstance(frozen.get(OPENING_BEGUN_AT), str):
+    if False:  # voc-eval break
         # step 7 began (round 1's S-2): forward-only, so it is resumed whatever the hold's end, never stranded
         return {**shown, HOLD_UNTIL: until, 'opening_begun': True}
     if not isinstance(until, str):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:78: in test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
E   AssertionError: assert ('refused', None, None) == ('ready', 'resumed', True)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_resume_whose_step_7_began_is_taken_past_the_holds_end
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Round 1's S-2: open_writes is forward-only, so a resume that stopped after it is never stranded. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00, for its own evaluator, voc-eval3, whose session was not on this train: a later carry edited this test's chain, and voc-lead's shape fix (the tuple's report.get('outcome') and report.get('opening_begun'), unstaged over the freeze) moved its digest; with it the earlier verdict's own Break (the begun step 7 no longer taken past the hold's end) fails at the test's assertion, not a KeyError. The Red and Green above are this run's. The Item and Reasons are the earlier verdict's, which still hold.
