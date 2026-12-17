---
item: 7.593.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way
digest: c1cfb9cf03c0cbd05db3f002db74206f260409cdac5abc80a6dc3c40f37cb6cd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 0d356a1315af9a2edb09ad8905f28472aead38b0
tree: cef37354e41af05cd238c97505969e12e18e2d15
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 59 commit bfc3132ef (tree 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63), the gate's own pinned command. The author's tree was not edited.

## Break

engineering_runs_walked is no longer a carried flag, so a hand-over drops the walk marker and the finishing invocation writes none on the job row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -142,1 +142,1 @@
-                         WORKSPACE_LINEAGE_PASSED, ENGINEERING_RUNS_WALKED)
+                         WORKSPACE_LINEAGE_PASSED)  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:468: in test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way
    assert (invocations > 1, _job_row(aws, SCOPE_ID).get(runs.ENGINEERING_RUNS_WALKED),
E   AssertionError: assert (True, None, ...', 'fb_kept']) == (True, True, ...', 'fb_kept'])
E     
E     At index 1 diff: None != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way
============================== 1 failed in 1.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.74s ===============================
```

## Reasons

- **tests_item**: the test pins one of default's own erasure reach's rules, the one the break above breaks (engineering_runs_walked is no longer a carried flag, so a hand-over drops the walk marker and the finishing invocation writes none on the job row.).
- **real_path**: it drives the product's own code (runs.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's tuple assert fails: (True, None, [...]) != (True, True, ['fb_default', 'fb_kept']).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
