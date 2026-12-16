---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought[bool]
digest: 75070fd5bb2a9dfd4475262a21462f1620b339905aeaa0a3e9f0acf6829c01ed
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought[bool]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A summary value that is no count (a bool) is read as a nought instead of being left for the mark to refuse. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -128,2 +128,2 @@
-        return sum(value.values())
-    return value
+        return sum(value.values())
+    return value if _is_count(value) else 0  # voc-eval2 break
```

## Red

```
_ test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought[bool] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:90: in test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought
    assert (answer.get('summary') or {}).get('accounts_in_neither_group') == bad
E   AssertionError: assert 0 == True
E    +  where 0 = <built-in method get of dict object at 0xe8350d4e5d80>('accounts_in_neither_group')
E    +    where <built-in method get of dict object at 0xe8350d4e5d80> = ({'rows_verified': 1, 'projects_verified': 1, 'accounts_in_neither_group': 0, 'settings_verified': 1, ...}).get
E    +      where {'rows_verified': 1, 'projects_verified': 1, 'accounts_in_neither_group': 0, 'settings_verified': 1, ...} = <built-in method get of dict object at 0xe8350d504b00>('summary')
E    +        where <built-in method get of dict object at 0xe8350d504b00> = {'status': 'ready', 'summary': {'rows_verified': 1, 'projects_verified': 1, 'accounts_in_neither_group': 0, 'settings_verified': 1, ...}}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought[bool]
============================== 1 failed in 0.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_summary_value_that_is_no_count_is_left_for_the_mark_to_refuse_never_a_nought[bool]
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a summary value that is no count (a bool) is read as a nought instead of being left for the mark to refuse.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('summary') or {}).get('accounts_in_neither_group') == bad
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
