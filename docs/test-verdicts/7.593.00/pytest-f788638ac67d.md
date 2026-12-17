---
item: 7.593.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 59 commit bfc3132ef (tree 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63), the gate's own pinned command. The author's tree was not edited.

## Break

walks_engineering_runs no longer compares the job's workspace with the engineering scope's, so another workspace's job walks the engineering runs (cited-only walk and lineage) too. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -219,1 +219,1 @@
-    return own is not None and ws == own.ws
+    return own is not None  # voc-eval2 break
```

## Red

```
_ TestDefaultsOwnErasure.test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:603: in test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run
    assert (result['status'], reaching_past(calls, OTHER_WS), _left_under(aws, SCOPE_ID),
E   AssertionError: assert ('completed',...'fb_default']) == ('completed',...'fb_default'])
E     
E     At index 1 diff: [('Query', 'test-engineering', ['WS#default#RUNLIST#2026-11']), ('Query', 'test-engineering', ['WS#default#RUNLIST#2026-12']), ('Query', 'test-engineering', ['WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#RUNLIST#2026-11']), ('Query', 'test-engineering', ['WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#RUN#01JD0000000000000000000005']), ('Query', 'test-engineering', ['WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#RUNLIST#2026-12']), ('Query', 'test-agents', ['ISSUE_RUN#default']), ('Query', 'test-engineering', ['WS#default#RUNLIST#2026-11']), ('Query', 'test-engineering', ['WS#default#RUNLIST...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run
============================== 1 failed in 1.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of default's own erasure reach's rules, the one the break above breaks (walks_engineering_runs no longer compares the job's workspace with the engineering scope's, so another workspace's job walks the engineering runs (cited-only walk and lineage) too.).
- **real_path**: it drives the product's own code (engineering_lineage.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's tuple assert fails: reaching_past(calls, OTHER_WS) lists voc-engineering calls instead of [], and the run's objects or id may also go.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree cef37354 at 0d356a1315af9a2edb09ad8905f28472aead38b0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
