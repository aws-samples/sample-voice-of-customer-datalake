---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at
digest: 782ae391306a9da465f751f06c17c8c7bf3400179a74943a8b46a7704c48c831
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The last check's digest rules (copy_transforms) look at each link's object through object_copied/object_listed instead of leaving it unlooked at. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2965,1 +2965,1 @@
-    return _transforms(store, ws, objects_checked=False)
+    return _transforms(store, ws, objects_checked=True)  # voc-eval2 break
```

## Red

```
___ test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at ___
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py:37: in test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at
    assert asked == []
E   AssertionError: assert ['ws/ws_01M9Z...9abcdef.json'] == []
E     
E     Left contains one more item: 'ws/ws_01M9ZBJH2B8ZPSH5XMN98C37DE/raw/radar_acme/2026/11/30/r1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check_radar.py::test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the last check's digest rules (copy_transforms) look at each link's object through object_copied/object_listed instead of leaving it unlooked at.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert asked == []
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
