---
item: 7.626.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_its_reserve_is_at_most_its_caps
digest: 74fe29d4e0886fc29c2ad213c21e7ba6d976af293112820a3922e2ef5525761b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The importers run within their time: an app store collection stops before its part's time limit without moving its watermarks past what it read, and a webscraper that runs out of time resumes where i…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_its_reserve_is_at_most_its_caps
```



## Break

`True` made `False` (line 205).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_parts.py b/voc-datalake/plugins/_shared/app_reviews_parts.py
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -202,7 +202,7 @@
             return True
         due = min(self._collected() + in_storefront + PAGE_REVIEWS, self._cap)
         if self._budget.has_time_to_collect(due):
-            return True
+            return False
         self.refused = True
         return False
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:127: in test_its_reserve_is_at_most_its_caps
E   assert False is True
E    +  where False = <_shared.app_reviews_parts.CollectionTime object at 0xf601df7c0ad0>()
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_its_reserve_is_at_most_its_caps
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `app_reviews_parts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** Its reserve is at most its caps.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 205)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's reserve fix of voc-lead's 18:10 BLOCK; voc-lead 12-21 19:19) at 70aceb5cd with 7.626.00's working tree.
