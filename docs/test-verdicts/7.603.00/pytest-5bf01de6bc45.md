---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_the_projects_steps_copies_compare_alike
digest: 1e3df4d48e8c0b8ad059e283b15bf441604d2f5877959ac53280256bfdfd7dbd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_the_projects_steps_copies_compare_alike
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Only the first step's families are walked on a table two steps share (voc-projects: projects and docshares), so default's docshares copies match no source and refuse gone_in_deployment. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -316,1 +316,1 @@
-            families = [family for step in names for family in steps[step][1]]
+            families = [family for step in names[:1] for family in steps[step][1]] # voc-eval2 break
```

## Red

```
_________________ test_the_projects_steps_copies_compare_alike _________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:258: in test_the_projects_steps_copies_compare_alike
    assert (answer.get('status'), (answer.get('summary') or {}).get('tables_compared')) == ('ready', 2), answer
E   AssertionError: {'status': 'refused', 'reason': 'rollback_rows_differ', 'differences': [{'table': 'voc-projects', 'family': 'docshares', 'kind': 'gone_in_deployment', 'count': 2}]}
E   assert ('refused', None) == ('ready', 2)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_the_projects_steps_copies_compare_alike
============================== 1 failed in 1.30s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_the_projects_steps_copies_compare_alike
============================== 1 passed in 1.39s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (only the first step's families are walked on a table two steps share (voc-projects: projects and docshares), so default's docshares copies match no source and refuse gone_in_deployment.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), (answer.get('summary') or {}).get('tables_compared')) == ('ready', 2), answer
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
