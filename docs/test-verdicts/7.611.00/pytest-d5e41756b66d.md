---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erased_sources_silver_and_raw_copies_go_each_after_its_own_tombstone
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erased_sources_silver_and_raw_copies_go_each_after_its_own_tombstone
```



## Break

The copy tombstone's store is written 'S3' instead of 's3'.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -126,7 +126,7 @@
 FAMILIES: Final = ('raw', 'silver', 'memory-imports', 'processed', 'engineering')
 #: The copies' own tombstones: one partition beside the sources', never an item's key.
 TOMBSTONE_SOURCE: Final = 'migration_copy'
-STORE_S3: Final = 's3'
+STORE_S3: Final = 'S3'  # voc-eval break
 #: The record attributes read (the role's GetItem grant names them: lib/utils/workspace-resolution-grants.ts).
 RECORD_ATTRIBUTES: Final = ('pk', 'sk', 'gone', 'parts', 'pages')
 COUNTERS: Final = ('gone_read', 'gone_copies_erased', 'gone_unlabelled', 'gone_not_erased', 'gone_copy_source_back',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:153: in test_an_erased_sources_silver_and_raw_copies_go_each_after_its_own_tombstone
E   AssertionError: assert ('S3', 'eg_01.... 17 request') == ('s3', 'eg_01.... 17 request')
E     
E     At index 0 diff: 'S3' != 's3'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_an_erased_sources_silver_and_raw_copies_go_each_after_its_own_tombstone
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** An erased sources silver and raw copies go each after its own tombstone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy tombstone's store is written 'S3' instead of 's3'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
