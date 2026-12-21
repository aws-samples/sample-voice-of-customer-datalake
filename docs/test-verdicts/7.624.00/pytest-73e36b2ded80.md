---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAMessageRefusedAsMalformed::test_is_set_aside_with_its_raw_key_and_the_watermarks_move
digest: 21e944e68428c2348b7f161979dce76f994ff63d7bba4b535987e81f2c57a2de
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 24fc181d1
tree: b1fb598e0d0c92e11783e21b446a580cd7d4241f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAMessageRefusedAsMalformed::test_is_set_aside_with_its_raw_key_and_the_watermarks_move
```



## Break

3 made 4 (line 408).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -415,7 +415,7 @@
 def raw_object_key(uri: str) -> str:
     """The raw object's key as Data explorer shows it: the bucket's name left out, and a workspace's own root too
     (``ws/{ws}/raw/…`` reads ``raw/…`` there, as every key on the explorer's wire does)."""
-    key = uri.split("/", 3)[3] if uri.startswith("s3://") and uri.count("/") >= 3 else uri
+    key = uri.split("/", 4)[3] if uri.startswith("s3://") and uri.count("/") >= 3 else uri
     return key.split("/", 2)[2] if key.startswith("ws/") and key.count("/") >= 2 else key
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:103: in test_is_set_aside_with_its_raw_key_and_the_watermarks_move
E   AssertionError: assert False
E    +  where False = <built-in method startswith of str object at 0xfdfb0a4c4930>('r1: set aside, SQS refused it (InvalidMessageContents); its raw object: raw/test_source/')
E    +    where <built-in method startswith of str object at 0xfdfb0a4c4930> = 'r1: set aside, SQS refused it (InvalidMessageContents); its raw object: raw'.startswith
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestAMessageRefusedAsMalformed::test_is_set_aside_with_its_raw_key_and_the_watermarks_move
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** Is set aside with its raw key and the watermarks move.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (3 made 4 (line 408)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's parts 1-3; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at d66fc1a34, tree 25887c96): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
