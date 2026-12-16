---
item: 7.390.00
test: voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_every_project_row_record_names_its_time_by_its_action_never_deleted_at
digest: ca518c3511d296fd3fac1c0a5652ba7f3c522edd47c8c0e5a4883f2e48c4ea89
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

7.338.00's follow-ups, the three it named: one field name for one action on the platform's records, the other record sources reserved, and the scraper with no name whose URL's host took a reserved id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_every_project_row_record_names_its_time_by_its_action_never_deleted_at
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

Every tombstone record says `deleted_at` again, whatever its action (the base's one field).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -97,7 +97,7 @@
     ``action``, when given, is the record's (``action``) and decides its time's name: a de-identification's
     (``DEIDENTIFY_TIME_FIELDS``: the attempt's ``started_at``, the outcome's ``deidentified_at``); a deletion's (no
     action: a deleted item's tombstone; or any other, a ballots erasure's ``erasing`` / ``erased``) ``deleted_at``."""
-    time_field = DEIDENTIFY_TIME_FIELDS.get(action or '', 'deleted_at')
+    time_field = 'deleted_at'
     return {
         **tombstone_key(source, item_id, scope), 'source': source, 'store': store,
         'mode': run['mode'], 'run_id': run['run_id'], 'legal_basis': legal_basis_for(run, source),
```

## Red

```
_ TestAnErasureByEmailReachesTheWorkspacesProjects.test_every_project_row_record_names_its_time_by_its_action_never_deleted_at _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_project_erasure.py:372: in test_every_project_row_record_names_its_time_by_its_action_never_deleted_at
    assert {(row['action'], tuple(field for field in TIME_FIELDS if field in row)) for row in records} == {
E   AssertionError: assert {('deidentifi...eleted_at',))} == {('deidentifi...tarted_at',))}
E     
E     Extra items in the left set:
E     ('deidentifying', ('deleted_at',))
E     ('deidentified', ('deleted_at',))
E     Extra items in the right set:
E     ('deidentified', ('deidentified_at',))
E     ('deidentifying', ('started_at',))
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_every_project_row_record_names_its_time_by_its_action_never_deleted_at
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_every_project_row_record_names_its_time_by_its_action_never_deleted_at
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

## Reasons

- **Tests the item.** Every project row record names its time by its action never deleted at.
- **Real path.** The real code under test (the retention worker's erasures through its handler over moto, the source profiles' save rules, the scrapers API's own routes): nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every tombstone record says `deleted_at` again, whatever its action (the base's one field)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.390.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.390.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
