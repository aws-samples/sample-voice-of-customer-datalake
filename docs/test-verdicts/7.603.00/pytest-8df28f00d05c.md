---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A part's count by family becomes its largest family, not its total. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -128,1 +128,1 @@
-        return sum(value.values())
+        return max(value.values())  # voc-eval2 break
```

## Red

```
____ test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:78: in test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks
    assert (answer.get('summary') or {}).get('objects_expired') == 3
E   AssertionError: assert 2 == 3
E    +  where 2 = <built-in method get of dict object at 0xea283def6dc0>('objects_expired')
E    +    where <built-in method get of dict object at 0xea283def6dc0> = ({'rows_verified': 1, 'projects_verified': 1, 'members_verified': 3, 'members_admin': 1, ...}).get
E    +      where {'rows_verified': 1, 'projects_verified': 1, 'members_verified': 3, 'members_admin': 1, ...} = <built-in method get of dict object at 0xea283daae0c0>('summary')
E    +        where <built-in method get of dict object at 0xea283daae0c0> = {'status': 'ready', 'summary': {'rows_verified': 1, 'projects_verified': 1, 'members_verified': 3, 'members_admin': 1, ...}}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_a_parts_count_by_family_is_its_total_and_the_summary_is_the_marks
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a part's count by family becomes its largest family, not its total.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('summary') or {}).get('objects_expired') == 3
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
