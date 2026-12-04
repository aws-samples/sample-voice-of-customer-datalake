---
item: 7.286.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_handler_imports_in_an_operators_shell_with_no_environment_set
digest: a8adb553d86e7157f9650ac728d6f5d55ef57f100a8b56e46b7e45747c3cc145
verdict: ACCEPT
evaluator: voc-eval/207
author: voc-mp-d/author
sha: 44ba4ee03
tree: 1b965fca2cbe91ef7b3ca094ae5a834cdb12c5ba
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's dry run (scripts/workspaces/migrate_default.py, 3h-M1a), an operator script that changes nothing: it checks M1's preconditions in order and names each that fails (exit 0 ready only when every check passed and none is left unbuilt, 1 refused, 2 an AWS error, S0's own caught error included); a checkout that is not the release leaves the code checks not judged; a deployment that switched already has S0's gap check walked again; a failure queue not found refuses; S0's check runs as a dry run, writing nothing; the projects handler's NOT_YET is read in an operator's shell with no environment.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_handler_imports_in_an_operators_shell_with_no_environment_set
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 44ba4ee03, the carry's base.

## Break

The handler is imported without the API folder on the path (an operator's shell cannot).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -154,8 +154,6 @@
 def handler_not_yet() -> Mapping[Any, Any]:
     """api/projects_handler.py's ``NOT_YET``, as the checkout builds it (it is built from calls, so it is imported,
     never parsed); raises SetupError when the module or the map cannot be read (never a pass)."""
-    if str(API_DIR) not in sys.path:
-        sys.path.insert(0, str(API_DIR))
     try:
         import projects_handler
     except Exception as error:  # any failure to import is a refusal to judge, named
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:285: in test_the_handler_imports_in_an_operators_shell_with_no_environment_set
E   AssertionError: lt; print(len(migrate_default.handler_not_yet()))
E                                                                                                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^
E       File "<scratch>/voc-datalake/scripts/workspaces/migrate_default.py", line 160, in handler_not_yet
E         raise SetupError(f'api/projects_handler.py could not be imported: {type(error).__name__}') from error
E     migrate_default.SetupError: api/projects_handler.py could not be imported: ModuleNotFoundError
E     
E   assert 1 == 0
E    +  where 1 = CompletedProcess(args=['<scratch>/voc-datalake/.venv/bin/python', '-I', '-c', "import sys; sys....me__}\') from error\nmigrate_default.SetupError: api/projects_handler.py could not be imported: ModuleNotFoundError\n').returncode
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_handler_imports_in_an_operators_shell_with_no_environment_set
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The handler imports in an operators shell with no environment set.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, its checks, report and main) and S0's check and gap walk (`scripts/projects/switch_projects.py`), over the suite's readers and moto's AWS; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, check names and details are the test's literals over its own readers, not values computed.
- **Fails on the break.** With the break (the handler is imported without the API folder on the path (an operator's shell cannot)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/207 on voc-lead's carry of voc-mp-d's e557e2650 as 7.286.00 (tree 1b965fca, at 44ba4ee03), the first record of this test: the Break, Red and Green above are this run's.
