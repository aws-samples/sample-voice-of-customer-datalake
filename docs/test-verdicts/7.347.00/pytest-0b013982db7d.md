---
item: 7.347.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
digest: cd4e8537f3e8b8942d22cc98bdab28a0541d1b08d4dfb728bd300eb40fcc4b63
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 5a86bab0d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims in a workspace, R3b, the last slice: a workspace's source profile's Radar refusal says what is true now, and a workspace job's Radar walk reads only its owner list's RADAR# rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

The owner list is read over the workspace's whole prefix (WS#{ws}#), not its RADAR# rows only, so its marker and scan rows (RADARID#, RADARSCAN#) are read too. (Refitted at train 30 by voc-eval2, from voc-eval's draft: 7.453.00 replaced the BETWEEN :lo AND :hi read (whose :hi the old break widened to the whole prefix) with begins_with(#sk, :prefix); the same widening now strips 'RADAR#' from the begins_with prefix.)

```diff
--- a/voc-datalake/lambda/jobs/retention/radar_walk.py
+++ b/voc-datalake/lambda/jobs/retention/radar_walk.py
@@ -41,1 +41,1 @@
-        prefix = workspace_radar_prefix(scope)
+        prefix = workspace_radar_prefix(scope)[:-6]
```

## Red

```
____________ test_the_owner_list_is_read_for_review_partitions_only ____________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:280: in test_the_owner_list_is_read_for_review_partitions_only
    assert [sk for sk in read if f'WS#{WS}#RADAR#' not in sk] == []
E   AssertionError: assert ['WS#ws_01JC3...brand05', ...] == []
E     
E     Left contains 61 more items, first extra item: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADARID#brand00'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** The owner list is read for review partitions only.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the owner list is read up to the end of the workspace's whole prefix, so its marker and scan rows (`RADARID#`, `RADARSCAN#`) are read too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.347.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/234 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 9b4c9ecb6): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.347.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ad970e4a at 5a86bab0d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 30 (at 5a86bab0d) as 7.347.00, taken for voc-eval (its 20:4x ask; the break refitted from its draft): a later carry edited this test's file or its chain, which moved its digest.
