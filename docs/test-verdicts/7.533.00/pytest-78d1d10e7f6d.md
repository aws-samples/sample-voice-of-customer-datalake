---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_resumed_opening_with_no_name_stops_before_any_write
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_resumed_opening_with_no_name_stops_before_any_write
```

## Break

(Refitted to the code as it is now, the same rule: an opening with no name no longer stops before any write: the routes and step 7 run first and the listing key's stop (default_name_unread) is answered only after them.) In `voc-datalake/scripts/workspaces/migrate_opening.py`, `if 'pk' not in listing:` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_opening.py b/voc-datalake/scripts/workspaces/migrate_opening.py
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -247,10 +247,9 @@
     listing key and the guard); the first stop is the answer."""
     guard = _guard_for(held, holder)
     listing = _listing_key(steps, default)
-    if 'pk' not in listing:
-        return listing
     stopped = _routed(steps, default, guard) if routes else None
-    return stopped if stopped is not None else then(listing, guard)
+    answer = stopped if stopped is not None else then(listing, guard)  # voc-eval3 break
+    return listing if 'pk' not in listing else answer  # voc-eval3 break
 
 
 def opening_for(steps: OpeningSteps) -> Callable[[Any, str, str, str], dict[str, Any]]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py:126: in test_a_resumed_opening_with_no_name_stops_before_any_write
E   AssertionError: assert ['listing-nam...-writes', ...] == ['listing-name']
E     
E     Left contains 6 more items, first extra item: 'counters'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_opening_hold.py::test_a_resumed_opening_with_no_name_stops_before_any_write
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
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_opening_hold.py .           [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_resumed_opening_with_no_name_stops_before_any_write`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
