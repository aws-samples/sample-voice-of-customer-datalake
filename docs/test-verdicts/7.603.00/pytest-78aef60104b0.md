---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Walks a stopped run read to their end (raw, silver) are skipped by the next run instead of being read again from their start. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -115,1 +115,1 @@
-    done = False
+    done = bool(row.get('done'))  # voc-eval2 break
```

## Red

```
_______ test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:320: in test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again
    assert [key for key in again if '/raw/' in key or '/silver/' in key] == [
E   AssertionError: assert [] == ['ws/ws_01M9W...a0b0c0d.json']
E     
E     Right contains 3 more items, first extra item: 'ws/ws_01M9WS5TDAK7WXTCKNMB0ZTC6P/raw/web/2026/01/01/f1/0123456789abcdef.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.41s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (walks a stopped run read to their end (raw, silver) are skipped by the next run instead of being read again from their start.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert [raw/silver keys in again] == [raw/silver keys in first] fails: [] against the first run's raw and silver keys
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
