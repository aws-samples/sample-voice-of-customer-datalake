---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
digest: 28a378a44ae578bd9d8a86e84cc9303980798c282e58badfcb46cf5d6a97757d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
@@ -1541,7 +1541,7 @@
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
___________ test_past_the_mark_defaults_job_moves_both_data_versions ___________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py:35: in test_past_the_mark_defaults_job_moves_both_data_versions
    assert versions.get(f'WS#{default}#METRIC#meta') == 1   # default's copies went: its readers' caches move on
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert None == 1
E    +  where None = <built-in method get of dict object at 0xe9a227573900>('WS#ws_01M9ZBJGSY8AHX8QWRBV09WGG7#METRIC#meta')
E    +    where <built-in method get of dict object at 0xe9a227573900> = {'METRIC#meta': Decimal('1')}.get
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach_owed.py::test_past_the_mark_defaults_job_moves_both_data_versions
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **Tests the item.** Past the mark defaults job moves both data versions.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the extra data_version bump for default's own partition on a flipped run is dropped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.469.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
