---
item: 7.302.00
test: voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_company_persona_librarys_two_path_gate_checks_each_path
digest: f42aaed020bd7dae07bf3d414111bd43dced13d49912840c55b9b04bc3966ac7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The company persona library takes its workspace (3h-S3c part 4), behind the projects seam.
- The library's 8 routes (`COMPANY_PERSONA_ROUTES`: the list, generate, import, the jobs list and a job's status, a
  persona's edit, delete and note) act in the request's scope, as the projects API's middleware resolves it.
- In a workspace the library is its own container, `WS#{ws}#PROJECT#company_personas`. Every member reads it, and
  only that workspace's admin writes it (`require_library_admin`: `admin_bypass`, never the deployment's `admins`
  group, never a delegated credential). The deployment's library keeps the deployment's `admins`, as before.
- The library's avatar regenerate stays refused in a workspace, for 3h-S6.
- With the projects' switch off (`RESOLVE` off, as in production until the flip) the library is the deployment's
  whatever the request's `X-Workspace-Id`, exactly as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_company_persona_librarys_two_path_gate_checks_each_path
```

Every run below is this command, run from the root of a scratch tree checked out at bd21202f1 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The gate's branch is chosen by the scope's membership instead of its workspace. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/shared/company_personas_routes.py b/voc-datalake/lambda/shared/company_personas_routes.py
--- a/voc-datalake/lambda/shared/company_personas_routes.py
+++ b/voc-datalake/lambda/shared/company_personas_routes.py
@@ -103,7 +103,7 @@
     """403 unless the library's admin acting for themselves (never a delegated credential or an agent): the
     deployment's ``admins`` on its library, only the workspace's admin role on a workspace's (a two-path gate, pinned by
     test_route_admin_gates.py)."""
-    if request_scope().workspace is None:
+    if request_scope().membership is None:
         require_admin_caller(request_caller())
     else:
         _require_workspace_library_admin()
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_admin_gates.py F                 [100%]
voc-datalake/lambda/api/test/test_route_admin_gates.py:1542: in test_the_company_persona_librarys_two_path_gate_checks_each_path
E   AssertionError: assert 'request_scop...rship is None' == 'request_scop...space is None'
E     
E     - request_scope().workspace is None
E     ?                 ^^ -  ---
E     + request_scope().membership is None
E     ?                 ^^^^^  ++
FAILED voc-datalake/lambda/api/test/test_route_admin_gates.py::test_the_company_persona_librarys_two_path_gate_checks_each_path
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `company_personas_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_admin_gates.py .                 [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_admin_gates.py .                 [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_admin_gates.py .                 [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **tests_item**: `require_library_admin` is one `if` on `request_scope().workspace is None`: `require_admin_caller` on the deployment's library, `_require_workspace_library_admin` on a workspace's, and that one raises unless the caller acts for themselves and passes `admin_bypass` with the workspace's membership.
- **real_path**: the gate's own source (`shared/company_personas_routes.py`), parsed with `ast`: the test reads the code that runs, not a copy.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected shape (the one `if`, its test, the two calls, the refusal) is the test's literals, compared with the parsed source.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval2: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
