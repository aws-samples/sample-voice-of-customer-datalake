---
item: 7.626.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_it_is_left_while_the_reserve_is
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_it_is_left_while_the_reserve_is
```



## Break

`>=` made `>` (line 247).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_parts.py b/voc-datalake/plugins/_shared/app_reviews_parts.py
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -258,7 +258,7 @@
         ``PER_REVIEW_RESERVE_SECONDS`` for each of the *reviews* it would then send (no budget: always)."""
         if self._remaining_ms is None:
             return True
-        return self._remaining_ms() / 1000 >= COLLECTION_RESERVE_SECONDS + PER_REVIEW_RESERVE_SECONDS * reviews
+        return self._remaining_ms() / 1000 > COLLECTION_RESERVE_SECONDS + PER_REVIEW_RESERVE_SECONDS * reviews
 
     @contextmanager
     def timing_app(self) -> Generator[None, None, None]:
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:108: in test_it_is_left_while_the_reserve_is
E   assert [False, False] == [True, False]
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestTheTimeToCollect::test_it_is_left_while_the_reserve_is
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

- **Tests the item.** It is left while the reserve is.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`>=` made `>` (line 247)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's app reviews deadline, cap nit and webscraper place; voc-lead 12-21 17:34) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
