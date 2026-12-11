---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
digest: 257192ea27e9b04839d0ac729c1b68550d8582e37f8a112f3ded21d6cdf18f95
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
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
@@ -104,7 +104,7 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py F          [100%]
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py:28: in test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
E   AssertionError: expected call not found.
E   Expected: get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk, holder, held_at, hold_until')
E     Actual: get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=False, ProjectionExpression='pk, sk, holder, held_at, hold_until')
E   
E   pytest introspection follows:
E   
E   Kwargs:
E   assert {'Key': {'pk'..., hold_until'} == {'Key': {'pk'..., hold_until'}
FAILED voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
