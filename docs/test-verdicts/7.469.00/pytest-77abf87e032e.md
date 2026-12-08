---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
digest: 8e01f6cf60eda9337ab086188457c96f2e52be15d68e0087a56ba3c5d798e45a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

The extra data_version bump for default's own partition on a flipped run is dropped.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1261,7 +1261,7 @@
                 bump_data_version(tables['aggregates'], named)
         elif state['deleted_items'] > before[0]:
             bump_data_version(tables['aggregates'])
-        if state.get(AS_DEPLOYMENT_OF) and _workspace_items(state) > before[2]:
+        if False and state.get(AS_DEPLOYMENT_OF) and _workspace_items(state) > before[2]:  # voc-eval break
             # default is active past the mark: its own readers' caches move on too
             bump_data_version(tables['aggregates'], scope_from_message({WORKSPACE_FIELD: state[AS_DEPLOYMENT_OF]}))
         if state['deleted_radar_items'] > before[1] and STORE_RADAR in tables:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:35: in test_past_the_mark_defaults_job_moves_both_data_versions
E   AssertionError: assert None == 1
E    +  where None = <built-in method get of dict object at 0xfb55cf6fb280>('WS#ws_01M9ARCRVMQSRT6ZM1TWDR0N8Y#METRIC#meta')
E    +    where <built-in method get of dict object at 0xfb55cf6fb280> = {'METRIC#meta': Decimal('1')}.get
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py .     [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Past the mark defaults job moves both data versions.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the extra data_version bump for default's own partition on a flipped run is dropped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
