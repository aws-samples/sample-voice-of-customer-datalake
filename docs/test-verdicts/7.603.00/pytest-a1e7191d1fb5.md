---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
digest: fa66a68b0e69135a8280b72393e2497b918e7f282d2702a4c5a79ee7070d4ddd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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

A stopped walk's checkpoint cursor is ignored, so the next run starts the raw walk again from its start instead of resuming at its next page, and reads the first page twice. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_readback.py b/voc-datalake/scripts/workspaces/migration_readback.py
--- a/voc-datalake/scripts/workspaces/migration_readback.py
+++ b/voc-datalake/scripts/workspaces/migration_readback.py
@@ -114,7 +114,7 @@
     answer is its own read: only the walk a stopped run was reading resumes)."""
     key = readback_key(ws, walk.family, store.delta)
     row = store.checkpoint(key) or {}
-    cursor = row.get('cursor') if not row.get('done') else None
+    cursor = None  # voc-eval2 break
     pages = int(row.get('pages', 0)) if cursor else 0
     done = False
     while not done:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_readback.py:125: in test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
E   AssertionError: assert 6 == 5
E    +  where 6 = len(['ws/ws_01MA1XZ83CWAH537020Z1D2S3H/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/raw...537020Z1D2S3H/memory-imports/imp_0123abcd.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/processed/reviews_a/2026-11-30.csv'])
E    +  and   5 = len({'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/memory-imports/imp_0123abcd.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/processed/revi...01/02/f1/fedcba9876543210.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'})
E    +    where {'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/memory-imports/imp_0123abcd.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/processed/revi...01/02/f1/fedcba9876543210.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'} = set(['ws/ws_01MA1XZ83CWAH537020Z1D2S3H/raw/web/2026/01/01/f1/0123456789abcdef.json', 'ws/ws_01MA1XZ83CWAH537020Z1D2S3H/raw...537020Z1D2S3H/me
FAILED voc-datalake/lambda/shared/test/test_migration_readback.py::test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice
========================= 1 failed, 1 warning in 1.10s =========================
```

## Green

After `migration_readback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_readback.py .             [100%]
========================= 1 passed, 1 warning in 1.10s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
