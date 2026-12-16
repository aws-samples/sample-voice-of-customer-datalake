---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_walk_resumes_page_by_page_and_its_records_name_every_key
digest: 45f3377a8b87f7cafcc01ceec271acbb923cc7c14ef7c48665ef9e3b955e77a0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_walk_resumes_page_by_page_and_its_records_name_every_key
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The records reader stops before the walk's last counted page, so the key recorded on the resumed second page is never read back. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4378,2 +4378,2 @@
-            if page > pages:
-                return found
+            if page >= pages:  # voc-eval2 break
+                return found
```

## Red

```
______ test_the_walk_resumes_page_by_page_and_its_records_name_every_key _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:239: in test_the_walk_resumes_page_by_page_and_its_records_name_every_key
    assert reports[-1].get('objects_gone_named') == [{'family': 'raw', 'key': RAW_TWO, 'kind': NO_TOMBSTONE}]
E   AssertionError: assert [] == [{'family': '... tombstone)'}]
E     
E     Right contains one more item: {'family': 'raw', 'key': 'raw/web/2026/01/02/f1/fedcba9876543210.json', 'kind': 'gone (no tombstone)'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_walk_resumes_page_by_page_and_its_records_name_every_key
============================== 1 failed in 1.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_walk_resumes_page_by_page_and_its_records_name_every_key
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the records reader stops before the walk's last counted page, so the key recorded on the resumed second page is never read back.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The objects_gone_named assertion on the last report fails: [] instead of [{'family': 'raw', 'key': RAW_TWO}]. The states and reason assertions still pass.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
