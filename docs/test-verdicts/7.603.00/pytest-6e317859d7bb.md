---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
digest: 5d5c03b0ba98ae5d4c414490446faa3f98dacb3a86b3b11c7540a9f9ec1261bc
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Outside a delta pass (delta empty) verify_rows no longer refuses delta_only and judges default against M2's own pre-freeze records. (Refitted on the carried tree: The same `if not store.delta:` now also guards verify_objects_gone and verify_settings; anchored on verify_rows' docstring end; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -192,2 +192,2 @@
-    copy's yardstick): its answer."""
-    if not store.delta:
+    copy's yardstick): its answer."""
+    if store.delta is None:  # voc-eval2 break
```

## Red

```
_________________ test_outside_a_delta_pass_the_verify_refuses _________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py:171: in test_outside_a_delta_pass_the_verify_refuses
    assert answer == {'status': 'refused', 'reason': 'delta_only'}
E   AssertionError: assert {'status': 'r... 'extra': 1}]} == {'status': 'r... 'delta_only'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'rows_differ'} != {'reason': 'delta_only'}
E     Left contains 1 more item:
E     {'differences': [{'extra': 1,
E                       'family': 'settings',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
============================== 1 failed in 1.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 1.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (outside a delta pass (delta empty) verify_rows no longer refuses delta_only and judges default against M2's own pre-freeze records. (Refitted on the carried tree: The same `if not store.delta:` now also guards verify_objects_gone and verify_settings; anchored on verify_rows' docstring end; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'delta_only'} fails (a rows_differ or delta_not_done refusal instead)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
