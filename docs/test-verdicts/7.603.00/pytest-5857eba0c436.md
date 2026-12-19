---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_wired_step_reads_its_two_named_reads_alone_beside_the_tables_and_renews_as_the_runs_holder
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_wired_step_reads_its_two_named_reads_alone_beside_the_tables_and_renews_as_the_runs_holder
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The wired step renews the hold under default's workspace id rather than as the run's holder. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_counters.py b/voc-datalake/scripts/workspaces/migration_counters.py
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -255,6 +255,6 @@
         live = mappings_live(aws.client('lambda'), name)
         points = None if not live else iterator_age_points(aws.client('cloudwatch'), name, now())
         return rebuild_counters(feedback, aggregates, default, stream_drained=drained(points) if live else True,
-                                mappings=live, renew=lambda: bool(held.renew_lock(holder)), now=now)
+                                mappings=live, renew=lambda: bool(held.renew_lock(default)), now=now)  # voc-eval2 break
 
     return counters
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_counters.py:236: in test_the_wired_step_reads_its_two_named_reads_alone_beside_the_tables_and_renews_as_the_runs_holder
E   AssertionError: assert {'ws_01JC3Q8Z...X2Y4A5B6C7D8'} == {'migration-m3-run1'}
E     
E     Extra items in the left set:
E     'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Extra items in the right set:
E     'migration-m3-run1'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_wired_step_reads_its_two_named_reads_alone_beside_the_tables_and_renews_as_the_runs_holder
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migration_counters.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the wired step renews the hold under default's workspace id rather than as the run's holder.).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert set(held.renewed) == {'migration-m3-run1'} fails: the set holds default's id (WS)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
