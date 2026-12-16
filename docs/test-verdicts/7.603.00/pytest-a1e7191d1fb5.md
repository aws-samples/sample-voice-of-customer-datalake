---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
digest: 5ace6d5fb14f07e2d3e5f879ac0175339f950d5ab5ade7d89d51267c91de1838
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A stopped walk's checkpoint cursor is ignored, so the next run starts the raw walk again from its start instead of resuming at its next page, and reads the first page twice. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -117,1 +117,1 @@
-    cursor = row.get('cursor') if not row.get('done') else None
+    cursor = None  # voc-eval2 break
```

## Red

```
_ test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice _
<scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py:125: in test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
    assert len(reads) == len(set(reads)) == 5   # the rest once each, the first page never again
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 6 == 5
E    +  where 6 = len(['ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/raw...26YCF55DT8BS5/memory-imports/imp_0123abcd.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/processed/reviews_a/2026-11-30.csv'])
E    +  and   5 = len({'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/memory-imports/imp_0123abcd.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/processed/revi...01/02/f1/fedcba9876543210.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'})
E    +    where {'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/memory-imports/imp_0123abcd.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/processed/revi...01/02/f1/fedcba9876543210.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'} = set(['ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/raw...26YCF55DT8BS5/memory-imports/imp_0123abcd.json', 'ws/ws_01M9ZBJH2X8RF26YCF55DT8BS5/processed/reviews_a/2026-11-30.csv'])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a stopped walk's checkpoint cursor is ignored, so the next run starts the raw walk again from its start instead of resuming at its next page, and reads the first page twice.).
- **real_path**: it drives the product's own code (migration_readback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert len(reads) == len(set(reads)) == 5 fails: 6 reads (RAW_ONE twice) against 5 distinct
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
