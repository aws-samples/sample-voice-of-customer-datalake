---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
digest: 0069ccfd66ee03b2493721c5e87995e0a94ca5e0ee5a8f475e09263d2505fe3a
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

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
```

## Break

Mark_held drops the migrating-default check and refuses only a default with no META, so an active default is marked.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -804,7 +804,7 @@
     if not is_workspace_id(default):   # 7.496.00 (voc-lead's nit on 7.476.00): its own name, before META's read
         return report(m1.REFUSED, reason=DEFAULT_NOT_A_WORKSPACE, **shown)
     meta = store.meta(default)
-    if not m1.is_migrations_default(meta):
+    if not meta:  # voc-eval break
         return report(m1.REFUSED, reason=mark_writer.DEFAULT_NOT_MIGRATING, **shown)
     try:
         row = mark_writer.mark_row_for(default, holder, now(), release=store.release(), operator=store.operator(),
```

## Red

```
______________ test_a_default_no_longer_migrating_is_never_marked ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:281: in test_a_default_no_longer_migrating_is_never_marked
    assert _mark_held(script, fake, {'workspace_id': OURS, 'freeze_holder': HOLDER}).get('reason') == \
E   AssertionError: assert None == 'default_not_migrating'
E    +  where None = <built-in method get of dict object at 0xfec599900ac0>('reason')
E    +    where <built-in method get of dict object at 0xfec599900ac0> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _mark_held(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_mark.MarkingStore object at 0xfec599a59940>, {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'freeze_holder': 'migration-m3-run123'})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
============================== 1 failed in 1.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_default_no_longer_migrating_is_never_marked
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

## Reasons

`test_a_default_no_longer_migrating_is_never_marked`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.476.00, for its own evaluator (voc-lead's 09:46 split gives 7.496.00's re-judged files to voc-eval): 7.496.00 edited this test's file or its chain, which moved its digest, and the code it breaks. This Break is the earlier one's rule on the code as it is now (The workspace-id check is now a statement of its own, before META's read, so the break removes only the is_migrations_default half). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
