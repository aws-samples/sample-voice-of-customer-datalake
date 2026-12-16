---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A person's hourly AI report counters (`FORMREPORTRATE#`) are no longer placed short-lived, so the forms copy takes them (the family table's helper, `_forms`).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -94,7 +94,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, 'FORMREPORTRATE_X#' if sk == 'FORMREPORTRATE#' else sk, owner, names_sort_key) for key in keys)
 
 
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
```

## Red

```
_____ test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py:100: in test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied
    assert left.isdisjoint(copied_sort_keys)
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of set object at 0xe36e94c643c0>({'FORM#f1', 'FORM#pf_9bec2f3da3fa36c1', 'FORMFUNNEL#f1#2026-12-01', 'FORMREPORT#f1#rep_1', 'FORMREPORTRATE#sub-1#2026120110', 'FORMREV#f1#000001', ...})
E    +    where <built-in method isdisjoint of set object at 0xe36e94c643c0> = {'FORM#f9', 'FORMDRAFT#sub-1#2026120110', 'FORMDRAFT#sub-1#f1', 'FORMREPORTRATE#sub-1#2026120110', 'FORMSESSION#f1#s1'}.isdisjoint
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_forms.py::test_the_visit_and_draft_rows_and_a_workspaces_form_are_never_copied
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.25s ===============================
```

## Reasons

- **Tests the item.** The visit and draft rows and a workspaces form are never copied.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a person's hourly AI report counters (`FORMREPORTRATE#`) are no longer placed as short-lived: the forms copy takes them), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.345.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
