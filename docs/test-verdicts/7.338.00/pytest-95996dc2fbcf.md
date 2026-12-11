---
item: 7.338.00
test: voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_a_source_profile_named_asks_is_refused_on_save_its_partition_holding_the_erasures_records
digest: f569d849228ba596dea7d43d07325d749c329c647a2aab4bea79d90b6bc96628
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.324.00 to 7.330.00's deferred follow-ups, fixes only: a workspace project delete's registry mark takes the start its fence kept (META read again after the fence), and a delete that marked the registry and then could not write its audit row says so in the log; an ask's erasure record says `deidentified_at`, never `deleted_at`; the source id `asks`, the partition of those records, is reserved for a new source profile and a new scraper.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_a_source_profile_named_asks_is_refused_on_save_its_partition_holding_the_erasures_records
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

`asks` is not reserved: a new source of that id may take it (the base).

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -139,7 +139,7 @@
 #: engineering/agent_memory/erasure.py, a person erased from the agents' memory). Refused as the whole-file ids are: a
 #: new one only, a stored one kept.
 RECORD_SOURCE_IDS: Final = frozenset({
-    'asks', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
+    'asks_', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
     'workspace_members', 'prioritization', 'unknown', 'migration_saved_links',
 })
 #: The ids of an app's own source, under which a job files its records beside that app's items' (7.338.00's
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py F    [100%]
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py:45: in test_a_source_profile_named_asks_is_refused_on_save_its_partition_holding_the_erasures_records
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_a_source_profile_named_asks_is_refused_on_save_its_partition_holding_the_erasures_records
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A source profile named asks is refused on save its partition holding the erasures records.
- **Real path.** The real routes and jobs (`api/projects.py`, the scrapers and source-profile saves, `jobs/retention/participants.py`) over moto tables, Cognito and the model stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (`asks` is not reserved: a new source profile may take it (the base)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.338.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.338.00: 7.390.00 (its named follow-ups) edited this test's chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.338.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.338.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
