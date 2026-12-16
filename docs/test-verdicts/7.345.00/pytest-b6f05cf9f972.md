---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
digest: 23f92695697a03dc8d24f72d5864671527dd068774c4776e35743c844b6d50a0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

Each page is counted as the one before it, so the checkpoint never moves past the first page.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3009,7 +3009,7 @@
         stopped_at = partial(_refused_stop, report, lock, workspace_id=ws, families=_shown(families), pages=pages)
         try:
             after = _held_for_a_page(store, holder, partial(
-                _copy_one_page, store, step, ws, key, families, cursor, pages + 1, now, guard, holder, inline), lock)
+                _copy_one_page, store, step, ws, key, families, cursor, pages, now, guard, holder, inline), lock)
         except PageLockHeld as yielded:  # an erasure waits or holds the lock: a rerun resumes from the checkpoint
             return stopped_at(reason=yielded.reason, **shown_inline())
         except DefaultNotMigrating:  # opened or deleted since the last page
```

## Red

```
___ test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py:111: in test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
    assert (form or {}).get('document_id') == DOCUMENT
E   AssertionError: assert None == 'doc_1'
E    +  where None = <built-in method get of dict object at 0xf4081122bd00>('document_id')
E    +    where <built-in method get of dict object at 0xf4081122bd00> = (None or {}).get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_defaults_code_finds_the_copied_pin_form_its_pins_and_test_responses
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

- **Tests the item.** Defaults code finds the copied pin form its pins and test responses.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 634, one condition changed: `_copy_one_page, store, step, ws, key, families, cursor, pages + 1, now), lock)` becomes `_copy_one_page, store, step, ws, key, families, cursor, pages, now), lock)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named (the plugins and design-tools steps held at their edges, and M2h2's merge). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.345.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
