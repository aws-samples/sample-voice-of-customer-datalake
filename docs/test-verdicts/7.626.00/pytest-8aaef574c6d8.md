---
item: 7.626.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_with_time_left_it_is_unchanged[none]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_with_time_left_it_is_unchanged[none]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (70aceb5cd with 7.626.00's first parts applied, unstaged: voc-mp-d's app reviews deadline, the cap nit and the webscraper's place and order) at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (tree 69bf83bb), the gate's own pinned command. The author's tree was not edited.

## Break

Android calls a collection with no deadline cut short for time, so its watermarks never move. In the scratch tree:

```diff
--- a/voc-datalake/plugins/app_reviews_android/ingestor/handler.py
+++ b/voc-datalake/plugins/app_reviews_android/ingestor/handler.py
@@ -126,1 +126,1 @@
-        return StoppedForTime(collected, started=started, total=len(locales)) if has_time.refused else collected
+        return StoppedForTime(collected, started=started, total=len(locales)) if has_time.refused or not self.budget.limited else collected
```

## Red

```
__________________ test_with_time_left_it_is_unchanged[none] ___________________
<scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py:65: in test_with_time_left_it_is_unchanged
    assert (type(result), len(result), calls) == (list, 500, [200, 200, 100])
E   AssertionError: assert (<class '_sha...00, 200, 100]) == (<class 'list...00, 200, 100])
E     
E     At index 0 diff: <class '_shared.app_reviews_utils.StoppedForTime'> != <class 'list'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_with_time_left_it_is_unchanged[none]
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_with_time_left_it_is_unchanged[none]
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.626.00 (the app stores' collection stops in time)'s rules, the one the break above breaks (android calls a collection with no deadline cut short for time, so its watermarks never move).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree fd23de09 at 30e8fe5f733fa6d349793a5936af605babfc3928 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
