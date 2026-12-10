---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
digest: 588160561364406d749a5e87994f540a113d8bacbc315a3c3598df9da1cc3ccb
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
```

## Break

In `voc-datalake/lambda/shared/migration_freeze.py`, `row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,` became `row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=False,`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -79,7 +79,7 @@
 def hold_row(workspaces: Any) -> dict[str, Any] | None:
     """M3's freeze row as the hold's readers read it (``HOLD_READ_ATTRIBUTES``, one strongly consistent GetItem), or
     None when there is no row or it is not M3's own (``M3_HOLDER_PREFIX``). A failed read raises."""
-    row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
+    row = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=False,
                               ProjectionExpression=', '.join(HOLD_READ_ATTRIBUTES)).get('Item')
     if not row or not str(row.get('holder') or '').startswith(M3_HOLDER_PREFIX):
         return None
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant _
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py:28: in test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
    table.get_item.assert_called_once_with(Key=dict(FREEZE_KEY), ConsistentRead=True,
E   AssertionError: expected call not found.
E   Expected: get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk, holder, held_at, hold_until')
E     Actual: get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=False, ProjectionExpression='pk, sk, holder, held_at, hold_until')
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'Key': {'pk'..., hold_until'} == {'Key': {'pk'..., hold_until'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'ConsistentRead': False} != {'ConsistentRead': True}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
========================= 1 failed, 36 passed in 2.12s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]

============================== 1 passed in 0.30s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]

============================== 1 passed in 0.30s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]

============================== 1 passed in 0.30s ===============================
```

## Reasons

`test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
