---
item: 7.345.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
digest: adee2f2d9da44efb193f67ac683e97543cdebb3de82bc5b525f4adc29a3ca25e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) An erasure by name stays the deployment's alone: the migration's copy in default is never reached.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/form_tests.py b/voc-datalake/lambda/jobs/retention/form_tests.py
index 0e14efae3..cc8d4fbb1 100644
--- a/voc-datalake/lambda/jobs/retention/form_tests.py
+++ b/voc-datalake/lambda/jobs/retention/form_tests.py
@@ -208,7 +208,7 @@
         # freeze, and no other workspace.
         # 7.469.00: default's own job run as the deployment's scope past the mark reaches default's partition too
         copy = self._run.get(AS_DEPLOYMENT_OF) or migrating_default(self._workspaces)
-        if copy is None:
+        if copy is not None:
             return None
         return {'ws': [copy], 'listing': None, 'listing_done': True, 'at': {}, DEPLOYMENT_DONE: True}
 
```

## Red

```
_ TestErasure.test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests.py:205: in test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
    assert result['form_test_responses_deleted'] == 2
E   assert 1 == 2
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests.py::TestErasure::test_an_erasure_by_name_reaches_the_migrations_copy_and_no_other_workspace
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** An erasure by name reaches the migrations copy and no other workspace.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an erasure by name stays the deployment's alone: the migration's copy in default is never reached), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.345.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
