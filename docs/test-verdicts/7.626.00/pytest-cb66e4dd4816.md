---
item: 7.626.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_without_a_budget_there_is_always_time
digest: d1ab7094958f8bfe24e71e81fa8438a3387ed048e0c61734851c7b2956452fce
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_without_a_budget_there_is_always_time
```



## Break

`True` made `False` (line 246).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_parts.py b/voc-datalake/plugins/_shared/app_reviews_parts.py
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -257,7 +257,7 @@
         """True while an app's collection may go on: ``COLLECTION_RESERVE_SECONDS`` left, and
         ``PER_REVIEW_RESERVE_SECONDS`` for each of the *reviews* it would then send (no budget: always)."""
         if self._remaining_ms is None:
-            return True
+            return False
         return self._remaining_ms() / 1000 >= COLLECTION_RESERVE_SECONDS + PER_REVIEW_RESERVE_SECONDS * reviews
 
     @contextmanager
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:136: in test_without_a_budget_there_is_always_time
E   AssertionError: assert False is True
E    +  where False = has_time_to_collect()
E    +    where has_time_to_collect = <_shared.app_reviews_parts.RunBudget object at 0xf16e8c2e8ad0>.has_time_to_collect
E    +      where <_shared.app_reviews_parts.RunBudget object at 0xf16e8c2e8ad0> = <class '_shared.app_reviews_parts.RunBudget'>(None)
E    +        where <class '_shared.app_reviews_parts.RunBudget'> = parts.RunBudget
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_without_a_budget_there_is_always_time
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

- **Tests the item.** Without a budget there is always time.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`True` made `False` (line 246)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
