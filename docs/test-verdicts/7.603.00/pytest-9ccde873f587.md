---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_last_copy_matched_on_the_capped_page_is_no_stop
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_last_copy_matched_on_the_capped_page_is_no_stop
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A page that matches the last source wanted while more pages follow no longer ends the listing; any earlier page would still return at the loop's top, so only a match on the capped page uses up the pages and raises SourceWalkTooLong. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects_gone.py
+++ b/voc-datalake/scripts/workspaces/migration_objects_gone.py
@@ -121,1 +121,1 @@
-        if last is None or index >= len(wanted):   # the prefix's end (every key still wanted is not there), or done
+        if last is None:  # voc-eval2 break: a page that matched the last source wanted no longer ends the listing
```

## Red

```
___________ test_the_last_copy_matched_on_the_capped_page_is_no_stop ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:475: in <lambda>
    found = answered(lambda: gone.sources_present(['raw/a', 'raw/b'], page, 'raw', max_pages=10),
                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migration_objects_gone.py:124: in sources_present
    raise SourceWalkTooLong(family)
E   migration_objects_gone.SourceWalkTooLong: raw

The above exception was the direct cause of the following exception:
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:475: in test_the_last_copy_matched_on_the_capped_page_is_no_stop
    found = answered(lambda: gone.sources_present(['raw/a', 'raw/b'], page, 'raw', max_pages=10),
<scratch>/voc-datalake/lambda/shared/test/migrate_scripts.py:227: in answered
    raise AssertionError(f'{what}: {type(fault).__name__} escaped instead of an answer: {fault}') from fault
E   AssertionError: the capped page that matched the last source wanted: SourceWalkTooLong escaped instead of an answer: raw
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_last_copy_matched_on_the_capped_page_is_no_stop
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_last_copy_matched_on_the_capped_page_is_no_stop
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a page that matches the last source wanted while more pages follow no longer ends the listing; any earlier page would still return at the loop's top, so only a match on the capped page uses up the pages and raises SourceWalkTooLong.).
- **real_path**: it drives the product's own code (migration_objects_gone.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: line 378: answered() fails the test by name ('the capped page that matched the last source wanted: SourceWalkTooLong escaped instead of an answer'); the loop is bounded by max_pages.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
