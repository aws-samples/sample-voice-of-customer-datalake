---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_mark_naming_another_workspace_than_the_guards_default_is_refused
digest: 648b05a7fa91582c145c30e346476d32cdbee49daab7a0410edb3702834e22bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_mark_naming_another_workspace_than_the_guards_default_is_refused
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if not isinstance(default, str) or default != store.default_holder():` became `if not isinstance(default, str):  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -972,7 +972,7 @@
     if mark is None:
         return {'status': m1.REFUSED, 'reason': NOT_MARKED}
     default = mark.get(migration_mark.MIGRATED_TO)
-    if not isinstance(default, str) or default != store.default_holder():
+    if not isinstance(default, str):  # voc-eval3 break
         return {'status': m1.REFUSED, 'reason': MARK_NOT_DEFAULT}
     frozen = store.freeze_row()
     if frozen is None:
```

## Red

```
___ test_a_mark_naming_another_workspace_than_the_guards_default_is_refused ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_hold.py:126: in test_a_mark_naming_another_workspace_than_the_guards_default_is_refused
    assert _refused(script, HeldStore(mark=other)) == 'mark_not_default'
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_hold.py:115: in _refused
    assert seen == []   # step 7 never run
    ^^^^^^^^^^^^^^^^^
E   AssertionError: assert [('migration-...-m3-earlier')] == []
E     
E     Left contains one more item: ('migration-m3-run123', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'migration-m3-earlier')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_mark_naming_another_workspace_than_the_guards_default_is_refused
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_hold.py::test_a_mark_naming_another_workspace_than_the_guards_default_is_refused
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

`test_a_mark_naming_another_workspace_than_the_guards_default_is_refused`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.533.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_hold.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
