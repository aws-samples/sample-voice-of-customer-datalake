---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_step_7s_mark_stops_named_never_raises
digest: 8cbccf8403eed9a58d0ca9f680d616e3c6abac0fc5da8116f44a7626a0cd0814
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_step_7s_mark_stops_named_never_raises
```

## Break

In `voc-datalake/scripts/workspaces/migrate_opening.py`, `return _stop(LOCK_LOST, STEP_OPENING_BEGUN)` became `return _stop(LOCK_LOST, STEP_HOLD)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -219,7 +219,7 @@
     # 7.533.00 (round 1's S-2): from here step 7 is forward-only; the freeze row says so, so a resume that stops
     # after it is resumed again whatever the hold's end (the rollback cannot undo a begun open_writes)
     if not _renewed(guard):
-        return _stop(LOCK_LOST, STEP_OPENING_BEGUN)
+        return _stop(LOCK_LOST, STEP_HOLD)  # voc-eval3 break
     if not steps.store.mark_opening_begun(freeze_holder, steps.now().isoformat()):
         return _stop(OPENING_NOT_MARKED, STEP_OPENING_BEGUN)
     opened = writes.open_writes(steps.writes_store, default, apply=True, guard=guard, max_pages=steps.max_pages)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:194: in test_a_hold_lost_before_step_7s_mark_stops_named_never_raises
E   AssertionError: assert ('lock_lost', 'hold') == ('lock_lost', 'opening-begun')
E     
E     At index 1 diff: 'hold' != 'opening-begun'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_hold_lost_before_step_7s_mark_stops_named_never_raises
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `migrate_opening.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The renewal before the mark (outside any route's page) answers ``lock_lost``, as a page's would. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
