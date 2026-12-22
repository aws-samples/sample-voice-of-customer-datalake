---
item: 7.626.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_out_of_time_between_paging_rounds_it_keeps_what_it_got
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_out_of_time_between_paging_rounds_it_keeps_what_it_got
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (70aceb5cd with 7.626.00's first parts applied, unstaged: voc-mp-d's app reviews deadline, the cap nit and the webscraper's place and order) at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (tree 69bf83bb), the gate's own pinned command. The author's tree was not edited.

## Break

Android's paging rounds never ask the part's time, so a storefront's collection is read to its cap however little time is left. In the scratch tree:

```diff
--- a/voc-datalake/plugins/app_reviews_android/ingestor/play_client.py
+++ b/voc-datalake/plugins/app_reviews_android/ingestor/play_client.py
@@ -63,1 +63,1 @@
-            if round_ and not has_time(len(collected)):
+            if round_ and False:
```

## Red

```
_________ test_out_of_time_between_paging_rounds_it_keeps_what_it_got __________
<scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py:45: in test_out_of_time_between_paging_rounds_it_keeps_what_it_got
    assert isinstance(result, StoppedForTime)
E   AssertionError: assert False
E    +  where False = isinstance([{'reviewId': 'r0', 'content': 'review 0', 'at': datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.timezone.utc), 'c...ime.datetime(2025, 12, 31, 23, 55, tzinfo=datetime.timezone.utc), 'composite_id': 'android_com.acme.app_r5', ...}, ...], StoppedForTime)
FAILED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_out_of_time_between_paging_rounds_it_keeps_what_it_got
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/app_reviews_android/ingestor/test_android_collection_deadline.py::test_out_of_time_between_paging_rounds_it_keeps_what_it_got
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.626.00 (the app stores' collection stops in time)'s rules, the one the break above breaks (android's paging rounds never ask the part's time, so a storefront's collection is read to its cap however little time is left).
- **real_path**: it drives the product's own code (play_client.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f: the Break above is the earlier one's rule on the code as 7.626.00's reserve fix left it (the same rule, on the time check as the reserve fix left it, which is now told the reviews held (Android's paging rounds never ask the part's time)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree fd23de09 at 30e8fe5f733fa6d349793a5936af605babfc3928 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
