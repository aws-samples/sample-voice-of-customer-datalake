---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_a_malformed_value_fails_identity_at_import
digest: fa83f463fdd61a885bc19b26c3f3755d694aba85cf3cf80ce066aa35071e7f15
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_______________ test_a_malformed_value_fails_identity_at_import ________________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:223: in test_a_malformed_value_fails_identity_at_import
    with pytest.raises(ValueError, match='not a workspace id'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_a_malformed_value_fails_identity_at_import
============================== 1 failed in 0.53s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.47s ===============================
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

============================== 1 passed in 0.46s ===============================
```

## Reasons

A malformed value raises `ValueError` (`not a workspace id`) at the one read's import, so nothing starts on a wrong scope. Recorded for what it checks: the one read's import failing closed. It does not import `identity` itself (a second, unchecked read there passes it): voc-mp-l's follow-up from my 16:35 line. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 23's frozen sha (05fd5383d): the entry moved with 7.424.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
