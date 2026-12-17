---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_source_under_a_delete_marker_is_still_gone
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_source_under_a_delete_marker_is_still_gone
```



## Break

_versions marks delete markers as data versions.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -223,7 +223,7 @@
     found: list[dict[str, Any]] = []
     for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=key):
         found += [{**entry, 'marker': False} for entry in page.get('Versions', []) if entry.get('Key') == key]
-        found += [{**entry, 'marker': True} for entry in page.get('DeleteMarkers', []) if entry.get('Key') == key]
+        found += [{**entry, 'marker': False} for entry in page.get('DeleteMarkers', []) if entry.get('Key') == key]  # voc-eval break
     return found
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:205: in test_a_source_under_a_delete_marker_is_still_gone
E   assert (0, 0, 1) == (1, 0, 0)
E     
E     At index 0 diff: 0 != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_source_under_a_delete_marker_is_still_gone
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A source under a delete marker is still gone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_versions marks delete markers as data versions), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
