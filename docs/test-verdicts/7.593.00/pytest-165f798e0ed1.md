---
item: 7.593.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_default_job_whose_walk_was_skipped_holds_its_ids
digest: 811f4017fe218246d3afbb82aedd1cbc5b0ef71cc02efae12bfe350c10d40187
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Default's own erasure by email reaches the engineering runs after the move (docs/multi-workspace.md (e4), owed before run --apply is lifted; train 59; TENETS.md D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_default_job_whose_walk_was_skipped_holds_its_ids
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 59 commit bfc3132ef (tree 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63), the gate's own pinned command. The author's tree was not edited.

## Break

The settle rule stops requiring engineering_runs_walked on a workspace row, so a default job whose walk was skipped trusts its engineering_runs_complete True and its own ids go. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -203,2 +203,1 @@
-    if row.get('source') or (row.get(WORKSPACE_FIELD) and not row.get(AS_DEPLOYMENT_OF)
-                             and row.get(ENGINEERING_RUNS_WALKED) is not True):
+    if row.get('source'):  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_a_default_job_whose_walk_was_skipped_holds_its_ids _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:493: in test_a_default_job_whose_walk_was_skipped_holds_its_ids
    assert (result['status'], _ids(engineering, meta)) == ('completed', ['fb_default', 'fb_kept'])
E   AssertionError: assert ('completed', ['fb_kept']) == ('completed',...', 'fb_kept'])
E     
E     At index 1 diff: ['fb_kept'] != ['fb_default', 'fb_kept']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_default_job_whose_walk_was_skipped_holds_its_ids
============================== 1 failed in 1.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_default_job_whose_walk_was_skipped_holds_its_ids
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **tests_item**: the test pins one of default's own erasure reach's rules, the one the break above breaks (the settle rule stops requiring engineering_runs_walked on a workspace row, so a default job whose walk was skipped trusts its engineering_runs_complete True and its own ids go.).
- **real_path**: it drives the product's own code (engineering_lineage.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's tuple assert fails: ('completed', ['fb_kept']) != ('completed', ['fb_default', 'fb_kept']).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
