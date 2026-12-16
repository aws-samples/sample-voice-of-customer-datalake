---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check_projects.py::test_the_projects_steps_sources_match_the_deltas_records
digest: 5bb5d81466dab272c137eabfd8faa117e6069ff7c12f7e86dc487a24252228f6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check_projects.py::test_the_projects_steps_sources_match_the_deltas_records
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A source is digested by its keys' rewrite alone, without its family's rule (the series registry row's list row, the objects' names). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2968,1 +2968,1 @@
-            found.append((name, row, transform(copied) if transform is not None else copied))
+            found.append((name, row, copied))  # voc-eval2 break
```

## Red

```
___________ test_the_projects_steps_sources_match_the_deltas_records ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_projects.py:46: in test_the_projects_steps_sources_match_the_deltas_records
    assert answer.get('status') == 'ready', answer
E   AssertionError: {'status': 'refused', 'reason': 'last_check_differs', 'differences': [{'table': 'voc-projects', 'family': 'projects', 'changed': 3, 'new': 1, ...}]}
E   assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_projects.py::test_the_projects_steps_sources_match_the_deltas_records
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_projects.py::test_the_projects_steps_sources_match_the_deltas_records
============================== 1 passed in 1.25s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a source is digested by its keys' rewrite alone, without its family's rule (the series registry row's list row, the objects' names).).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer.get('status') == 'ready', answer fails: refused, last_check_differs
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
