---
item: 7.424.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
digest: 9239c8edb61f942838c4ce0202c8012be00f12d52ba2fa8b4f58d273246d6e1f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 05fd5383dc2731e73d97153ea186ddf34350d0f6
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 3: the engineering scope's workspace's export carries its engineering rows and lists its objects, an erasure reaches both scopes, and the ha…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
```

## Break

In `voc-datalake/lambda/jobs/retention/engineering_lineage.py`, `return tuple(dict.fromkeys((DEFAULT_ENGINEERING_SCOPE, scope)))` became `return (DEFAULT_ENGINEERING_SCOPE, scope)  # voc-eval3 break: default twice without the setting`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
index 1d2b5dc16..ac1fbf0d0 100644
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -93,7 +93,7 @@ def erasure_scopes(scope: str) -> tuple[str, ...]:
     while it is ``default``; with ``ENGINEERING_WORKSPACE`` set, ``default`` then the id, because M2 copies the
     engineering rows under the id and leaves the originals under ``default`` until its cleanup, and an erasure must
     reach every copy. In that order, each once."""
-    return tuple(dict.fromkeys((DEFAULT_ENGINEERING_SCOPE, scope)))
+    return (DEFAULT_ENGINEERING_SCOPE, scope)  # voc-eval3 break: default twice without the setting
 
 
 #: The scopes this process's erasures walk (``erasure_scopes`` of the one scope read at import); lib/stacks/
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ TestTheScopes.test_without_the_setting_the_walk_is_defaults_alone _______
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:166: in test_without_the_setting_the_walk_is_defaults_alone
    assert engineering_lineage.ERASURE_SCOPES == engineering_lineage.erasure_scopes('default') == ('default',)
E   AssertionError: assert ('default', 'default') == ('default',)
E     
E     Left contains one more item: 'default'
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
======================== 1 failed, 47 passed in 34.56s =========================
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

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.17s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.17s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]

============================== 1 passed in 0.17s ===============================
```

## Reasons

Without the setting the erasure walks `default` alone, byte for byte as before: the plumbing decision's no-flag claim on the erasure side. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
