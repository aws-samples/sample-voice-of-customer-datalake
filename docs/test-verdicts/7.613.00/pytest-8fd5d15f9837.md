---
item: 7.613.00
test: voc-datalake/lambda/api/test/test_settings_classification.py::TestKnownSourcesCache::test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first
digest: 96ec49a8b37d00551a24a731807419e9a98f6a0727c9d839c3e1c7192edc596f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_classification.py::TestKnownSourcesCache::test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 tip fc2b52645d923349e0a3b9be8e022dd1a95a614f (tree 16b65fba), the gate's own pinned command. The author's tree was not edited.

## Break

The memo unbounded. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/source_erasure.py
+++ b/voc-datalake/lambda/shared/source_erasure.py
@@ -117,1 +117,1 @@
-    while len(counted_sources_cache) >= COUNTED_SOURCES_MAX_SCOPES:
+    while False:
```

## Red

```
_ TestKnownSourcesCache.test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first _
<scratch>/voc-datalake/lambda/api/test/test_settings_classification.py:523: in test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first
    assert (len(names), names[0], names[-1]) == (cap, f'voc-aggregates-{5}', f'voc-aggregates-{cap + 4}')
E   AssertionError: assert (261, 'voc-ag...gregates-260') == (256, 'voc-ag...gregates-260')
E     
E     At index 0 diff: 261 != 256
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestKnownSourcesCache::test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first
============================== 1 failed in 2.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestKnownSourcesCache::test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 2.07s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the memo unbounded).
- **real_path**: it drives the product's own code (source_erasure.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison gets 261 entries where the cap, 256, is expected; the newest dropped instead of the oldest is red there too.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
