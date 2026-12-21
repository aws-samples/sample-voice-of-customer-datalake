---
item: 7.624.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_an_item_with_no_id_is_held_back_and_never_counted
digest: 85190524ae585bc938bea21d3978b81cbab3663f203c89b8b468d5d7cdf9635c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_an_item_with_no_id_is_held_back_and_never_counted
```



## Break

`False` made `True` (line 787).

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -799,7 +799,7 @@
         """True when *message* has an id and its source's policy in the run's scope keeps no raw copy
         (``raw_archive_permitted``); a profile that cannot be read is False (the message is held back)."""
         if not message.get("id"):
-            return False
+            return True
         try:
             return not raw_archive_permitted(self._source_of(message), self.scope)
         except Exception:  # (an unreadable profile fails closed: held back, as any failure)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py F      [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py:295: in test_an_item_with_no_id_is_held_back_and_never_counted
E   AssertionError: assert ([<class 'Run...st_id': 'r2'}) == ([<class 'Run...eError'>], {})
E     
E     At index 0 diff: [<class 'RuntimeError'>, <class 'RuntimeError'>, <class 'dict'>] != [<class 'RuntimeError'>, <class 'RuntimeError'>, <class 'RuntimeError'>]
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py::TestARefusedItemWhoseSourceKeepsNoRawCopy::test_an_item_with_no_id_is_held_back_and_never_counted
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_set_aside.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

## Reasons

- **Tests the item.** An item with no id is held back and never counted.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`False` made `True` (line 787)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's fix of voc-lead's WARN, the bound on a refused item with no raw copy; voc-lead 12-21 11:52) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
