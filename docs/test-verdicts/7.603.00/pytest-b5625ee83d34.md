---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_present_and_absent_sources_are_told_apart_across_pages
digest: ba625108d13be0c8ed0659125b3e242ca6fdad12d6a0f89d82f354f707d0334c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_present_and_absent_sources_are_told_apart_across_pages
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The merge skips a wanted source when the listing reaches it, so a present source is read as absent. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects_gone.py
+++ b/voc-datalake/scripts/workspaces/migration_objects_gone.py
@@ -116,1 +116,1 @@
-            while index < len(wanted) and wanted[index] < entry.key:
+            while index < len(wanted) and wanted[index] <= entry.key:  # voc-eval2 break
```

## Red

```
_________ test_present_and_absent_sources_are_told_apart_across_pages __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:445: in test_present_and_absent_sources_are_told_apart_across_pages
    assert gone.sources_present(['raw/a', 'raw/c', 'raw/e'], page, 'raw') == {'raw/a', 'raw/e'}
E   AssertionError: assert set() == {'raw/a', 'raw/e'}
E     
E     Extra items in the right set:
E     'raw/a'
E     'raw/e'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_present_and_absent_sources_are_told_apart_across_pages
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_present_and_absent_sources_are_told_apart_across_pages
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the merge skips a wanted source when the listing reaches it, so a present source is read as absent.).
- **real_path**: it drives the product's own code (migration_objects_gone.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The sources_present assertion fails: set() instead of {'raw/a', 'raw/e'}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
