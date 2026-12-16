---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_an_unsubscribe_after_the_last_check_is_carried_and_named
digest: 017a77a1ffb005bc2821b68160c5a4def19f46b296bbc7951acb40fb5cad2302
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_an_unsubscribe_after_the_last_check_is_carried_and_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A new unsubscribe is still named as carried (recopied) but its copy is never re-copied into default's copy. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -358,1 +358,1 @@
-            if not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew):
+            if False and not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew): # voc-eval2 break
```

## Red

```
________ test_an_unsubscribe_after_the_last_check_is_carried_and_named _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py:85: in test_an_unsubscribe_after_the_last_check_is_carried_and_named
    assert copy.get('Item', {}).get('status') == 'unsubscribed'
E   AssertionError: assert 'active' == 'unsubscribed'
E     
E     - unsubscribed
E     + active
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_an_unsubscribe_after_the_last_check_is_carried_and_named
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_an_unsubscribe_after_the_last_check_is_carried_and_named
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a new unsubscribe is still named as carried (recopied) but its copy is never re-copied into default's copy.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert copy.get('Item', {}).get('status') == 'unsubscribed'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
