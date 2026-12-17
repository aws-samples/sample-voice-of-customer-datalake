---
item: 7.593.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 59 commit bfc3132ef (tree 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63), the gate's own pinned command. The author's tree was not edited.

## Break

walks_here drops the own-scope check, so a job walks the engineering runs in any scope that walks them, not only its own. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -222,1 +222,1 @@
-    return here == (None if own is None else own.ws) and engineering_lineage.walks_engineering_runs(here)
+    return engineering_lineage.walks_engineering_runs(here)  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:501: in test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them
    assert [engineering_actors.walks_here(run, here) for run, here in (
E   assert [True, True, ..., False, True] == [True, False,... False, False]
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them
============================== 1 failed in 1.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

- **tests_item**: the test pins one of default's own erasure reach's rules, the one the break above breaks (walks_here drops the own-scope check, so a job walks the engineering runs in any scope that walks them, not only its own.).
- **real_path**: it drives the product's own code (engineering_actors.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's list assert fails: [True, True, True, True, False, False] != [True, False, True, False, False, False].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
