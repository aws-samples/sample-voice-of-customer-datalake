---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_a_malformed_value_fails_identity_at_import
digest: 5b0c598ecf9124cdb1118da03e6129a17aee580b444267af1ac142e5f51688c4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 1: the scope switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_a_malformed_value_fails_identity_at_import
```

## Break

`engineering_workspace` takes any value as the scope (its workspace-id check skipped). In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_scope.py b/voc-datalake/lambda/shared/engineering_scope.py
index 9f73a89d2..c5a66facb 100644
--- a/voc-datalake/lambda/shared/engineering_scope.py
+++ b/voc-datalake/lambda/shared/engineering_scope.py
@@ -38,7 +38,7 @@ def engineering_workspace(environ: Mapping[str, str] | None = None) -> str:
     value = (os.environ if environ is None else environ).get(ENGINEERING_WORKSPACE_ENV, '')
     if value == '':
         return DEFAULT_ENGINEERING_SCOPE
-    if not is_workspace_id(value):
+    if False:  # voc-eval3 break
         raise ValueError(f'{ENGINEERING_WORKSPACE_ENV} is set but is not a workspace id (ws_ and 26 Crockford base32 '
                          'characters): unset it for the scope default, or set the default workspace\'s id')
     return value
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______________ test_a_malformed_value_fails_identity_at_import ________________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:219: in test_a_malformed_value_fails_identity_at_import
    with pytest.raises(ValueError, match='not a workspace id'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError

FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_a_malformed_value_fails_identity_at_import
======================== 7 failed, 165 passed in 32.78s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

A malformed value raises `ValueError` (`not a workspace id`) at the one read's import, so nothing starts on a wrong scope. Recorded for what it checks: the one read's import failing closed. It does not import `identity` itself (a second, unchecked read there passes it): voc-mp-l's follow-up from my 16:35 line. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
