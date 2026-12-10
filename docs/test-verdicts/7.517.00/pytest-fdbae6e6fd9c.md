---
item: 7.517.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py::test_a_stop_beside_a_copy_that_goes_by_design_expires_nothing
digest: 48feaa4f9f562bd58a18379c8d90dcffe94c32cdaefe5120255e0e62ea49ef4e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-3b part 3b-3: memory, agents and agent_runs are placed stop in M3's delta (voc-lead's 09:36, from voc-mp-h's 07:53 survey).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py::test_a_stop_beside_a_copy_that_goes_by_design_expires_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 37's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a4ac625fb.

## Break

A memory's gone source is placed delete again, so M3 refuses it delta_not_built instead of stopping.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3375,7 +3375,7 @@
     # deployment's own rows of voc-memory or voc-agents with a delete: only a workspace's hard delete, on that
     # workspace's WS#{id}# keys (lib/customer-data-deletes.test.ts pins it). A delete added there one day (a memory
     # erasure, say) means placing these again: until then each such gone source stops M3.
-    'memory': GONE_STOP, 'agents': GONE_STOP, 'agent_runs': GONE_STOP,
+    'memory': GONE_DELETE, 'agents': GONE_STOP, 'agent_runs': GONE_STOP,  # voc-eval break
     'feedback': GONE_STOP,
     # the Radar's rows (7.427.00, 7.435.00): kept, as the design keeps them; only voc-retention removes them
     'radar': GONE_STOP, RADAR_REVIEWS: GONE_STOP,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py:101: in test_a_stop_beside_a_copy_that_goes_by_design_expires_nothing
E   AssertionError: assert ('refused', '... 'memory': 1}) == ('refused', '... 'memory': 1})
E     
E     At index 1 diff: 'delta_not_built' != 'delta_source_gone'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py::test_a_stop_beside_a_copy_that_goes_by_design_expires_nothing
========================= 1 failed, 1 warning in 1.03s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py .       [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_stops.py .       [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stop beside a copy that goes by design expires nothing.
- **Real path.** The real M3 delta-gone step (scripts/workspaces/migrate_copy.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a memory's gone source is placed delete again, so M3 refuses it delta_not_built instead of stopping), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 37 as 7.517.00 (at a4ac625fb, tree bdcf3133), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.517.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.517.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
