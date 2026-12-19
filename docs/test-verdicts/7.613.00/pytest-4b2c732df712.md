---
item: 7.613.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs[counted-read-fails]
digest: fdba9d751211c37aa9967eca16f7197d02c60a4f270c24008c049bcff8267450
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs[counted-read-fails]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 tip fc2b52645d923349e0a3b9be8e022dd1a95a614f (tree 16b65fba), the gate's own pinned command. The author's tree was not edited.

## Break

A failed counted read listing none, not the profiles. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2830,1 +2830,1 @@
-        return sorted(set(profile_ids))
+        return []
```

## Red

```
_ test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs[counted-read-fails] _
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:147: in test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs
    assert (status, answer.get('jobs'), answer.get('person_sources'), answer.get('sources')) == (200, [], listed, None)
E   AssertionError: assert (200, [], [], None) == (200, [], ['w...filed'], None)
E     
E     At index 2 diff: [] != ['web_acme_profiled']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs[counted-read-fails]
============================== 1 failed in 2.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs[counted-read-fails]
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 1.99s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (a failed counted read listing none, not the profiles).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison of the route's answer gets `[]` where the profile is expected. The route back on the strict read, a failed profiles read not caught, the log without the type and the log with the message each turn it red at its own assertions too.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
