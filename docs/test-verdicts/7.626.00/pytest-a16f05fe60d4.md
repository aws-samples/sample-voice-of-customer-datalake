---
item: 7.626.00
test: voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_a_view_ranks_it_on_its_original_text
digest: 187439b2aa54407cc904283b9460dca512157dea6dadc3191e7459605f50ba81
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
E     'lieferung'
E     'kam'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_a_view_ranks_it_on_its_original_text
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `feedback_similarity.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** A view ranks it on its original text.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Similar panel's ranking reads only the normalized text, with no fallback to the original, so an item whose translation failed ranks on its title and summary alone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's outlier fix, its readers; voc-lead 12-21 18:58) at 70aceb5cd with 7.626.00's working tree.
