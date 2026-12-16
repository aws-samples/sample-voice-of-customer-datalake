---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_outside_the_processed_walk_asks_no_head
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_outside_the_processed_walk_asks_no_head
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Every walk's gone source reads its copy's HEAD for the expiry rule, not only the processed walk's. The unstamped raw copy is still judged gone. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects_gone.py
+++ b/voc-datalake/scripts/workspaces/migration_objects_gone.py
@@ -152,1 +152,1 @@
-        if walk.expires:
+        if walk.expires or True:  # voc-eval2 break
```

## Red

```
__________ test_a_gone_source_outside_the_processed_walk_asks_no_head __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:261: in test_a_gone_source_outside_the_processed_walk_asks_no_head
    assert heads == []
E   AssertionError: assert ['ws/ws_01M9W...9abcdef.json'] == []
E     
E     Left contains one more item: 'ws/ws_01M9WS5T5Y2TCS5FCM9XT7830A/raw/web/2026/01/01/f1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_outside_the_processed_walk_asks_no_head
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_outside_the_processed_walk_asks_no_head
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (every walk's gone source reads its copy's HEAD for the expiry rule, not only the processed walk's. The unstamped raw copy is still judged gone.).
- **real_path**: it drives the product's own code (migration_objects_gone.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `heads == []` fails: heads holds the raw copy's key. objects_gone stays {'raw': 1}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
