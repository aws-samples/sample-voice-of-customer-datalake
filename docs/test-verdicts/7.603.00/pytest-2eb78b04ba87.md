---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes
digest: f1084f7486dabbaa98e0371af37809c73bafe3e566d60b6b83b6554b17b1e6cb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Whether the delta walks are done is never checked before any byte is read, so an unfinished delta is read and compared instead of being refused delta_not_done. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -179,1 +179,1 @@
-        if not _delta_done(store, ws, table, step):
+        if False:  # voc-eval2 break
```

## Red

```
_ test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes _
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:288: in test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes
    assert _verify(readback, world).get('reason') == 'delta_not_done'
E   AssertionError: assert 'objects_differ' == 'delta_not_done'
E     
E     - delta_not_done
E     + objects_differ
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (whether the delta walks are done is never checked before any byte is read, so an unfinished delta is read and compared instead of being refused delta_not_done.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(readback, world)['reason'] == 'delta_not_done' fails: 'objects_differ'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
