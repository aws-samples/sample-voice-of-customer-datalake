---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]
digest: dc57e2caa9ccc14455046140a9802c48cfb77d857430a4b1609375e72642e554
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

The cap drops M1's floor from the max, so an empty table gets 10 pages instead of 110. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_wiring.py b/voc-datalake/scripts/workspaces/migration_wiring.py
--- a/voc-datalake/scripts/workspaces/migration_wiring.py
+++ b/voc-datalake/scripts/workspaces/migration_wiring.py
@@ -113,7 +113,7 @@
     items over ``page_rows`` and twice the bytes over a page's read, plus ``SCAN_MARGIN``."""
     by_items = math.ceil(2 * max(item_count, 0) / page_rows)
     by_bytes = math.ceil(2 * max(size_bytes, 0) / PAGE_BYTES)
-    return max(floor, by_items, by_bytes) + SCAN_MARGIN
+    return max(by_items, by_bytes) + SCAN_MARGIN  # voc-eval2 break
 
 
 def participants_size(aws: Any, table_name: str) -> tuple[int, int]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py F               [100%]
voc-datalake/lambda/shared/test/test_migration_wiring.py:118: in test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes
E   AssertionError: assert 10 == 110
E    +  where 10 = <function scan_pages at 0xfa0a96056e50>(0, 0, floor=100)
E    +    where <function scan_pages at 0xfa0a96056e50> = <module 'migration_wiring' from 'voc-datalake/scripts/workspaces/migration_wiring.py'>.scan_pages
FAILED voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes[floor]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `migration_wiring.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.41s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
