---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_with_no_workspace_form_holding_rows_refuses_precondition_2
digest: 66447bde118a3ca3b87f757e2da8a718bc4f1021f3a85d570de73de5ee865331
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-1 of the migration into default: the dry run sorts every row of the deployment's scope into the family the migration treats it as (by its partition key and, where the design splits a partition, its sort key; a workspace's row, by its key or its form's owner attribute, never counted), counts each family and its rows that may hold a person's data, refuses a row no form claims (named by its form, never its key) and any row of a family with no workspace form yet (precondition 2), reads each table by key only within its page cap (never a partial count), and writes its report readable by its operator alone.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_with_no_workspace_form_holding_rows_refuses_precondition_2
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3682cac03, the carry's base.

## Break

Precondition 2 passes whatever families with no workspace form hold rows.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -562,7 +562,7 @@
     forms = ('none' if not blocked else 'rows of families with no workspace form or no M2 step yet: ' + ', '.join(
         f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)' for name, entry in blocked.items()))
     return [Check(0, 'families_placed', not unplaced, placed),
-            Check(2, 'families_have_workspace_forms', not blocked, forms)]
+            Check(2, 'families_have_workspace_forms', True, forms)]
 
 
 def families_block(counts: Mapping[str, families.FamilyCount] | None) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1558: in test_a_family_with_no_workspace_form_holding_rows_refuses_precondition_2
E   assert Check(precond...rson's data)") == Check(precond...rson's data)")
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['passed']
E     
E     Drill down into differing attribute passed:
E       passed: True != False
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_family_with_no_workspace_form_holding_rows_refuses_precondition_2
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A family with no workspace form holding rows refuses precondition 2.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (precondition 2 passes whatever families with no workspace form hold rows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 (7.314.00 to 7.316.00, at 7b9add4b5): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/230 on voc-lead's carry of voc-mp-d's precondition 0 stream rule and M2a (7.317.00 and 7.318.00, at 6c53138ce): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
