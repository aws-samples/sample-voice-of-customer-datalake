---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_watermarks.py::test_a_watermark_changed_after_the_delta_is_named
digest: 737fec3d8864cbe8216e8302e8ffb87d42d7cce327524eb990a50853a09414de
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_watermarks.py::test_a_watermark_changed_after_the_delta_is_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A held watermark no delta record matches is no longer counted as extra, so a watermark changed after the delta is named only as missing. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -160,2 +160,3 @@
-            tally[entry] -= 1
-            judged += 1
+            if tally[entry] > 0:   # voc-eval2 break
+                tally[entry] -= 1
+            judged += 1
```

## Red

```
______________ test_a_watermark_changed_after_the_delta_is_named _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_watermarks.py:48: in test_a_watermark_changed_after_the_delta_is_named
    assert (answer.get('reason'), first.get('missing'), first.get('extra')) == (
E   AssertionError: assert ('rows_differ', 1, 0) == ('rows_differ', 1, 1)
E     
E     At index 2 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_watermarks.py::test_a_watermark_changed_after_the_delta_is_named
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_watermarks.py::test_a_watermark_changed_after_the_delta_is_named
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a held watermark no delta record matches is no longer counted as extra, so a watermark changed after the delta is named only as missing.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (reason, missing, extra) == ('rows_differ', 1, 1) fails with ('rows_differ', 1, 0).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
