---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_default_whose_totals_differ_from_the_deployments_refuses_and_writes_nothing
digest: e552a303c7fcaa78fe97fcb3ddd0b53b4d530e049c28eb618f7434a26dfa8aa3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_default_whose_totals_differ_from_the_deployments_refuses_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Default's rows are written before the totals are compared, so a default whose totals differ still refuses counters_differ but has already written its counters, breaking the refuse-and-write-nothing rule. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_counters.py b/voc-datalake/scripts/workspaces/migration_counters.py
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -207,6 +207,7 @@
     try:
         rebuild.recompute_many(_renewing(scan_all(feedback, ConsistentRead=True), tick), (ours, theirs),
                                (None, None), started.isoformat())
+        rebuild.write_rows(aggregates, ours, started.isoformat(), apply=True)  # voc-eval2 break
         differ = _differ(ours, theirs)
         if differ:
             return {'status': REFUSED, 'reason': COUNTERS_DIFFER, 'rows_differing': len(differ),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_counters.py:108: in test_a_default_whose_totals_differ_from_the_deployments_refuses_and_writes_nothing
E   AssertionError: assert {('WS#ws_01JC...al('1')}, ...} == {}
E     
E     Left contains 47 more items:
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#delivery#positive', '2026-02-11'): {'count': Decimal('1')}}
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#other#neutral', '2026-02-12'): {'count': Decimal('1')}}
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#pricing#mixed', '2026-02-12'): {'count': Decimal('1')}}
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#pricing#neutral', '2026-02-11'): {'count': Decimal('1')}}
E     {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#category_sentiment#support#negative', '2026-06-15'): {'coun...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_default_whose_totals_differ_from_the_deployments_refuses_and_writes_nothing
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_counters.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (default's rows are written before the totals are compared, so a default whose totals differ still refuses counters_differ but has already written its counters, breaking the refuse-and-write-nothing rule.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(tables['rebuilt'], f'WS#{WS}#') == {} fails: the rebuilt table holds default's rows
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
