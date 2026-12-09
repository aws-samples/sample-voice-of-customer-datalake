---
item: 7.509.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py::TestTheEngineeringScopesDelete::test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too
digest: b4e8090b0e4c1c22e9de09a70c0915db353c6bdbf1b4a7bf0ab248958bb5787d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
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

delete_engineering_agents no longer filters out the names a CONNECTIONS#default original also gives: the deployment's shared credentials are deleted with the scope's own

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1382,7 +1382,7 @@
     named = _credentials_of(ctx, keys)
     if named:
         shared = shared_credential_names(ctx)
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
========================= 1 failed, 1 warning in 2.50s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py . [100%]
========================= 1 passed, 1 warning in 2.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Deletes the parameters its rows name but those a default original names too.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (delete_engineering_agents no longer filters out the names a CONNECTIONS#default original also gives: the deployment's shared credentials are deleted with the scope's own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
