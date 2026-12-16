---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written
digest: 14f26bb93684be6e36affc2b6474723610dbc30d7ff3b895477231cb6125d964
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The rebuild's bucketing counts each item twice, in both plans alike so the totals still agree, and default's rows are no longer what the aggregator would have written. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/rebuild_aggregates.py
+++ b/voc-datalake/scripts/retention/rebuild_aggregates.py
@@ -188,1 +188,1 @@
-        buckets.counts[(pk, day)][attribute] += 1
+        buckets.counts[(pk, day)][attribute] += 2  # voc-eval2 break
```

## Red

```
_ test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written _
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:67: in test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written
    assert _rows(tables['rebuilt'], f'WS#{WS}#') == _rows(tables['live'], f'WS#{WS}#')
E   AssertionError: assert {('WS#ws_01JC...al('2')}, ...} == {('WS#ws_01JC...al('1')}, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#pricing#neutral', '2026-02-11'): {'count': Decimal('2')}} != {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#pricing#neutral', '2026-02-11'): {'count': Decimal('1')}}
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#daily_profile_length#feedback_form#short', '2026-02-11'): {'count': Decimal('2'), 'metric_type': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#profile_length'}} != {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#daily_profile_length#feedback_form#sh...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_with_the_stream_drained_defaults_counters_are_what_the_aggregator_would_have_written
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the rebuild's bucketing counts each item twice, in both plans alike so the totals still agree, and default's rows are no longer what the aggregator would have written.).
- **real_path**: it drives the product's own code (rebuild_aggregates.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(tables['rebuilt'], 'WS#..#') == _rows(tables['live'], 'WS#..#') fails: every count doubled
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
