---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key
digest: 21ced387238634a2b3c044e5bebb4f2adc1d9e3862108ad23b17b7403ff7f4a2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The verify ignores a walk's recorded gone count, so a gone source still standing passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -301,2 +301,2 @@
-        if count := int(row.get('gone', 0)):
-            gone[walk.family] = count
+        if False and (count := int(row.get('gone', 0))):  # voc-eval2 break
+            gone[walk.family] = count
```

## Red

```
__ test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key __
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py:65: in test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key
    assert _verify(verify, world) == {'status': 'refused', 'reason': 'objects_gone', 'objects_gone': {'raw': 1},
E   AssertionError: assert {'status': 'r...'summary': {}} == {'status': 'r...tombstone)'}]}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {}}
E     Right contains 3 more items:
E     {'objects_gone': {'raw': 1},...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key
============================== 1 failed in 1.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_objects_gone.py::test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the verify ignores a walk's recorded gone count, so a gone source still standing passes.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The equality fails: {'status': 'ready', 'summary': {}} instead of the objects_gone refusal naming RAW_ONE.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
