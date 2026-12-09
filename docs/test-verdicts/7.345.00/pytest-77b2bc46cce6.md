---
item: 7.345.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
digest: 4509708daee0d1c879c80a411e557d2464af627c38f7322c715f3e2ced3f485e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `form_tests.py` line 207, one condition changed: `return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: Tr` becomes `return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: T`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/form_tests.py b/voc-datalake/lambda/jobs/retention/form_tests.py
index 0e14efae3..e473fed98 100644
--- a/voc-datalake/lambda/jobs/retention/form_tests.py
+++ b/voc-datalake/lambda/jobs/retention/form_tests.py
@@ -210,7 +210,7 @@ class FormTestEraser:
         copy = self._run.get(AS_DEPLOYMENT_OF) or migrating_default(self._workspaces)
         if copy is None:
             return None
-        return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: True}
+        return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: True}
 
     def _page(self, scope: WorkspaceScope | None, start: object) -> dict[str, Any] | None:
         """Tombstone, then delete, the matches of one page of ``scope``'s test responses; the next page's key."""
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ TestErasure.test_a_whole_source_erasure_reaches_the_migrations_copy_too ____
voc-datalake/lambda/jobs/retention/test/test_form_tests.py:214: in test_a_whole_source_erasure_reaches_the_migrations_copy_too
    assert (result['status'], result['form_test_responses_deleted']) == ('completed', 4)
E   AssertionError: assert ('failed', 4) == ('completed', 4)
E     
E     At index 0 diff: 'failed' != 'completed'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,260+0000","service":"test-voc","workspace_id":"ws_01M9DASFR12H6JE1Y9KBD91B1C"}
{"level":"ERROR","location":"_run:1514","message":"Retention run failed","timestamp":"2026-12-09 12:00:00,357+0000","service":"test-voc","mode":"erase","error_type":"ValueError","workspace_id":"DEPLOYMENT"}
{"_aws": {"Timestamp": 1796817600357, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "ValueError", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1514 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_a_whole_source_erasure_reaches_the_migrations_copy_too
============================== 1 failed in 0.46s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_form_tests.py .             [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** A whole source erasure reaches the migrations copy too.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `form_tests.py` line 207, one condition changed: `return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: Tr` becomes `return {'ws': [copy], 'listing': None, 'listing_done': False, 'at': {}, DEPLOYMENT_DONE: T`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
