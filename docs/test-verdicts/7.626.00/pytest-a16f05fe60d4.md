---
item: 7.626.00
test: voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_a_view_ranks_it_on_its_original_text
digest: ff16a530d971aba25657d5fd93677a3c3de2babc37044caf8cbbf0e70cd2765f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4adc07031
tree: 63fc24b3ccda345f543cbdb534ab3fe29ec0c7f4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_a_view_ranks_it_on_its_original_text
```



## Break

The Similar panel's ranking reads only the normalized text, with no fallback to the original, so an item whose translation failed ranks on its title and summary alone.

```diff
diff --git a/voc-datalake/lambda/shared/feedback_similarity.py b/voc-datalake/lambda/shared/feedback_similarity.py
--- a/voc-datalake/lambda/shared/feedback_similarity.py
+++ b/voc-datalake/lambda/shared/feedback_similarity.py
@@ -82,7 +82,7 @@
 def item_tokens(item: Mapping[str, Any]) -> frozenset[str]:
     """A review's tokens as the ranker compares them: its title, problem summary and text (the normalized text, else
     the original), the stop words left out (persona grounding ranks its fresh evidence on them too)."""
-    return tokens(item.get('title'), item.get('problem_summary'), item.get('normalized_text') or item.get('original_text'))
+    return tokens(item.get('title'), item.get('problem_summary'), item.get('normalized_text'))
 
 
 def _overlap(left: frozenset[str], right: frozenset[str]) -> float:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py F        [100%]
voc-datalake/lambda/api/test/test_failed_translation_readers.py:17: in test_a_view_ranks_it_on_its_original_text
E   AssertionError: assert frozenset({'l...t', 'parcel'}) == frozenset({'k...cel', 'spät'})
E     
E     Extra items in the right set:
E     'spät'
E     'kam'
E     'lieferung'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_a_view_ranks_it_on_its_original_text
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `feedback_similarity.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

## Reasons

- **Tests the item.** A view ranks it on its original text.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Similar panel's ranking reads only the normalized text, with no fallback to the original, so an item whose translation failed ranks on its title and summary alone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's outlier fix, its readers; voc-lead 12-21 18:58) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
