---
item: 7.509.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py::TestTheEngineeringScopesDelete::test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too
digest: 24a575eec92103e999de316f3adcd4bef0cef75d64ce80d65e6554bee27608cb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py::TestTheEngineeringScopesDelete::test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

Delete_engineering_agents no longer filters out the names a CONNECTIONS#default original also gives: the deployment's shared credentials are deleted with the scope's own.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1463,7 +1463,7 @@
         # M4's discard keeps every one: default's copies name the deployment's own credentials (M2 copied the rows,
         # never a parameter), and the discard's role holds no SSM grant (lib/utils/discard-workspace.ts).
         shared = frozenset(named) if is_discard_of_engineering(ctx) else shared_credential_names(ctx)
-        names = [name for name in named if name not in shared]
+        names = list(named)  # voc-eval break
         ctx.count(ENGINEERING_SHARED_CREDENTIALS_KEPT, len(named) - len(names))
         if names:
             ctx.count(ENGINEERING_CREDENTIALS, delete_engineering_parameters(ctx, names))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py:160: in test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too
E   AssertionError: assert ['/voc/engine...ssistant/key'] == ['/voc/engine.../conn-harbor']
E     
E     At index 0 diff: '/voc/engineering/_assistant/key' != '/voc/engineering-token/conn-harbor'
E     Right contains 4 more items, first extra item: '/voc/engineering/_assistant/key'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py::TestTheEngineeringScopesDelete::test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too
========================= 1 failed, 1 warning in 2.65s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.92s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 3.27s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 3.41s =========================
```

## Reasons

- **Tests the item.** Deletes the parameters its rows name but those a default original names too.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (delete_engineering_agents no longer filters out the names a CONNECTIONS#default original also gives: the deployment's shared credentials are deleted with the scope's own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
