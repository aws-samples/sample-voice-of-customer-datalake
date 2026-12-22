---
item: 7.627.00
test: voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestAnAppCutShortInItsPart::test_handed_on_and_cut_again_first_in_its_next_part_it_keeps_its_newest_date_back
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

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestAnAppCutShortInItsPart::test_handed_on_and_cut_again_first_in_its_next_part_it_keeps_its_newest_date_back
```



## Break

`and` made `or` (line 300).

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_utils.py b/voc-datalake/plugins/_shared/app_reviews_utils.py
--- a/voc-datalake/plugins/_shared/app_reviews_utils.py
+++ b/voc-datalake/plugins/_shared/app_reviews_utils.py
@@ -297,7 +297,7 @@
                         f"{len(enabled) - index} continue in part {ingestor.carried.part + 1}")
             return
         # (an app cut short may be handed to the next part unless it is the part's first: at most once a run)
-        next_part = ingestor.carried.part + 1 if ingestor.budget.limited and ingestor.budget.apps_started else None
+        next_part = ingestor.carried.part + 1 if ingestor.budget.limited or ingestor.budget.apps_started else None
         with ingestor.budget.timing_app():
             handed = yield from process_app_reviews(
                 app_config=app,
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py F [100%]
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py:196: in test_handed_on_and_cut_again_first_in_its_next_part_it_keeps_its_newest_date_back
E   AssertionError: assert (['b-1'], [na...rue)], [], []) == (['b-1', 'c-1..., 'last_run'])
E     
E     At index 0 diff: ['b-1'] != ['b-1', 'c-1']
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py::TestAnAppCutShortInItsPart::test_handed_on_and_cut_again_first_in_its_next_part_it_keeps_its_newest_date_back
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_app_reviews_collection_stopped.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** Handed on and cut again first in its next part it keeps its newest date back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`and` made `or` (line 300)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's items 1 and 3 and the avatars; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
