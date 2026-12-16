---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops
digest: 4c35b3ece1b66ce5cbe3b0170c072f28812eb6e0ffc3cd72792ad29dfe518988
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The members walk no longer renews the hold before each page, so a lost hold does not stop it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -252,3 +252,3 @@
-    pages = iter(store.records(ws, MEMBER_PREFIX))
-    while True:
-        if not renew():
+    pages = iter(store.records(ws, MEMBER_PREFIX))
+    while True:
+        if False:  # voc-eval2 break
```

## Red

```
________ test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py:65: in test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops
    assert len(calls) == 2   # before the one page, and before the answer that there is none
    ^^^^^^^^^^^^^^^^^^^^^^
E   assert 0 == 2
E    +  where 0 = len([])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_the_hold_is_renewed_before_each_page_and_a_lost_one_stops
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the members walk no longer renews the hold before each page, so a lost hold does not stop it.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert len(calls) == 2` receives 0.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
