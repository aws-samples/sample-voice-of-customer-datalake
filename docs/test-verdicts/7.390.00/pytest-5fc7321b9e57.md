---
item: 7.390.00
test: voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py::TestAnErasureByEmailReachesTheDeploymentsProjects::test_every_deployment_record_names_its_time_by_its_action_never_deleted_at
digest: fd17fe896883bedadacb2abaac6ea835a51b1a668bbf160ca8fe7510b384dfab
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py::TestAnErasureByEmailReachesTheDeploymentsProjects::test_every_deployment_record_names_its_time_by_its_action_never_deleted_at
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

Every tombstone record says `deleted_at` again, whatever its action (the base's one field).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -94,7 +94,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py:356: in test_every_deployment_record_names_its_time_by_its_action_never_deleted_at
E   AssertionError: assert {('deidentifi...eleted_at',))} == {('deidentifi...tarted_at',))}
E     
E     Extra items in the left set:
E     ('deidentified', ('deleted_at',))
E     ('deidentifying', ('deleted_at',))
E     Extra items in the right set:
E     ('deidentifying', ('started_at',))
E     ('deidentified', ('deidentified_at',))
FAILED voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py::TestAnErasureByEmailReachesTheDeploymentsProjects::test_every_deployment_record_names_its_time_by_its_action_never_deleted_at
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_deployment_project_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every deployment record names its time by its action never deleted at.
- **Real path.** The real code under test (the retention worker's erasures through its handler over moto, the source profiles' save rules, the scrapers API's own routes): nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every tombstone record says `deleted_at` again, whatever its action (the base's one field)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.390.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.390.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
