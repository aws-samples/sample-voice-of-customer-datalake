---
item: 7.626.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends
digest: 060308c1758ff7548ae41dd23b1e99575e4246f600cef56e67e8ed871810ff74
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (70aceb5cd with 7.626.00's parts so far applied, unstaged: voc-mp-d's app reviews deadline and its reserve fix, the cap nit, the webscraper's place and order and the outlier fix, and voc-mp-e's network guard) at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (tree 69bf83bb), the gate's own pinned command. The author's tree was not edited.

## Break

A collection's reserve is counted on the app's whole cap, not on what it holds and one page more, so an app of 20,000 reviews is refused even in a fresh part. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/app_reviews_parts.py
+++ b/voc-datalake/plugins/_shared/app_reviews_parts.py
@@ -203,1 +203,1 @@
-        due = min(self._collected() + in_storefront + PAGE_REVIEWS, self._cap)
+        due = self._cap
```

## Red

```
________ test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends ________
<scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py:82: in test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends
    assert (type(result), len(result), calls) == (list, 600, [200, 200, 200])
E   AssertionError: assert (<class '_sha...>, 200, [200]) == (<class 'list...00, 200, 200])
E     
E     At index 0 diff: <class '_shared.app_reviews_utils.StoppedForTime'> != <class 'list'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_an_app_of_20000_reviews_in_a_fresh_part_collects_and_ends
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.626.00 (the app stores' collection stops in time, its reserve counted on what it holds)'s rules, the one the break above breaks (a collection's reserve is counted on the app's whole cap, not on what it holds and one page more, so an app of 20,000 reviews is refused even in a fresh part).
- **real_path**: it drives the product's own code (app_reviews_parts.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree fd23de09 at 30e8fe5f733fa6d349793a5936af605babfc3928 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
