---
item: 7.347.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
digest: 45734e0ed4dc9fbd2650e86590f4e3bd7c0a4f3601dfb771f72b3efc0abb0d6f
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-h
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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

The owner list is read up to the end of the workspace's whole prefix, so its marker and scan rows (`RADARID#`, `RADARSCAN#`) are read too.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/radar_walk.py b/voc-datalake/lambda/jobs/retention/radar_walk.py
--- a/voc-datalake/lambda/jobs/retention/radar_walk.py
+++ b/voc-datalake/lambda/jobs/retention/radar_walk.py
@@ -44,7 +44,7 @@
         # BETWEEN is inclusive, so `after` itself is skipped.
         kwargs: dict[str, Any] = {**KEYS_ONLY, 'ExpressionAttributeNames': dict(KEYS_ONLY['ExpressionAttributeNames']),
                                   'ExpressionAttributeValues': {':lo': after or workspace_radar_prefix(scope),
-                                                                ':hi': workspace_radar_prefix(scope) + _PAST_THE_LAST}}
+                                                                ':hi': workspace_radar_prefix(scope)[:-6] + _PAST_THE_LAST}}
         for row in view.iter_query('pk', radar_owned_pk(scope), sort_condition='#sk BETWEEN :lo AND :hi', **kwargs):
             partition = str(row.get('sk') or '')
             if partition != after and is_workspace_review_partition(scope, partition):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:280: in test_the_owner_list_is_read_for_review_partitions_only
E   AssertionError: assert ['WS#ws_01JC3...brand05', ...] == []
E     
E     Left contains 61 more items, first extra item: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADARID#brand00'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_the_owner_list_is_read_for_review_partitions_only
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `radar_walk.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
