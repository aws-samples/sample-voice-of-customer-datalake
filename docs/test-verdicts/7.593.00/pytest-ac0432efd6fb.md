---
item: 7.593.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 59 commit bfc3132ef (tree 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63), the gate's own pinned command. The author's tree was not edited.

## Break

Reverts actors_start to the deployment's scope only, so default's own job never starts the engineering runs' walk after the move. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -228,2 +228,1 @@
-    if not engineering_lineage.walks_engineering_runs(None if scope is None else scope.ws) or \
-            tables.get(STORE_ENGINEERING) is None:
+    if scope is not None or tables.get(STORE_ENGINEERING) is None:  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:399: in test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace
    assert (_left_under(aws, SCOPE_ID), _ids(engineering, meta),
E   AssertionError: assert ({'ws/ws_01JD..._kept'], True) == ({'ws/ws_01JD..._kept'], True)
E     
E     At index 0 diff: {'ws/ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA/runs/01JD0000000000000000000005/_manifest/v1.json': 1, 'ws/ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA/runs/01JD0000000000000000000005/fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl': 1} != {'ws/ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA/runs/01JD0000000000000000000005/_manifest/v1.json': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace
============================== 1 failed in 1.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **tests_item**: the test pins one of default's own erasure reach's rules, the one the break above breaks (reverts actors_start to the deployment's scope only, so default's own job never starts the engineering runs' walk after the move.).
- **real_path**: it drives the product's own code (engineering_actors.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's tuple assert fails: the run's transcript is left beside its manifest and the run keeps fb_default (the job walked nothing, so its ids are held), instead of ({manifest: 1}, ['fb_kept'], True).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
