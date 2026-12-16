---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_run_record_keeps_the_object_stops_counts_never_a_key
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_run_record_keeps_the_object_stops_counts_never_a_key
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The run record keeps the report's named keys, so a gone source's key reaches the deployment's audit row. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -741,1 +741,1 @@
-                     'objects_gone', 'objects_expired', 'gone_to_apply')
+                     'objects_gone', 'objects_gone_named', 'objects_expired', 'gone_to_apply')  # voc-eval2 break
```

## Red

```
________ test_the_run_record_keeps_the_object_stops_counts_never_a_key _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:379: in test_the_run_record_keeps_the_object_stops_counts_never_a_key
    assert RAW_ONE not in str(row)
E   assert 'raw/web/202...9abcdef.json' not in "{'pk': 'MIG...mbstone)'}]}"
E     
E     'raw/web/2026/01/01...23456789abcdef.json' is contained here:
E       , 'key': 'raw/web/2026/01/01/f1/0123456789abcdef.json', 'kind': 'gone (no tombstone)'}]}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_run_record_keeps_the_object_stops_counts_never_a_key
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_the_run_record_keeps_the_object_stops_counts_never_a_key
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the run record keeps the report's named keys, so a gone source's key reaches the deployment's audit row.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `RAW_ONE not in str(row)` fails. objects_gone is still {'raw': 1}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
