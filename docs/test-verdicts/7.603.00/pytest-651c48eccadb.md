---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]
digest: 195362a0a652ba416ec17c435ae1cdaee7476140855f25a0f5efec5e126cdc59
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The cap drops M1's floor from the max, so an empty table gets 10 pages instead of 110. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_wiring.py
+++ b/voc-datalake/scripts/workspaces/migration_wiring.py
@@ -112,1 +112,1 @@
-    return max(floor, by_items, by_bytes) + SCAN_MARGIN
+    return max(by_items, by_bytes) + SCAN_MARGIN  # voc-eval2 break
```

## Red

```
_ test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py:107: in test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes
    assert wiring.scan_pages(items, size, floor=floor) == pages
E   AssertionError: assert 10 == 110
E    +  where 10 = <function scan_pages at 0xfce15c4510c0>(0, 0, floor=100)
E    +    where <function scan_pages at 0xfce15c4510c0> = <module 'migration_wiring' from '<scratch>/voc-datalake/scripts/workspaces/migration_wiring.py'>.scan_pages
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the cap drops M1's floor from the max, so an empty table gets 10 pages instead of 110.).
- **real_path**: it drives the product's own code (migration_wiring.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert wiring.scan_pages(items, size, floor=floor) == pages  (in the test function itself)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
