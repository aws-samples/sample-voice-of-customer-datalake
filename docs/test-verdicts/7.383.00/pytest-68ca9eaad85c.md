---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default
digest: 7df2baa2c0b15aa5465f6aae5669e72d89cc4e11cdf5229a102973dee1aac313
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the plugins and design-tools steps held at their edges (the review notes of 7.366.00 and 7.367.00): neither writes into a default that was opened or deleted after its opening checks, an AWS fa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default
```

## Break

In `scripts/workspaces/migrate_copy.py`, `return True` made `return False`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..8241cb4df 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -687,7 +687,7 @@ def _design_tools_to_write(there: Mapping[str, Any], tokens: Mapping[str, str])
         return False
     if there:
         raise copier.FamilyDiffers(DESIGN_TOOLS)
-    return True
+    return False
 
 
 def _copy_design_tools(store: Store, ws: str, tokens: Mapping[str, str], holder: str,
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
____ test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default _____
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:250: in test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default
    assert (report['outcome'], report['would_write'], world.writes) == ('would_copy_design_tools', True, [])
E   AssertionError: assert ('would_copy_...s', False, []) == ('would_copy_...ls', True, [])
E     
E     At index 1 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default
========================= 4 failed, 15 passed in 0.44s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

What it asserts: test a dry run says the tokens would be written into an empty default. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `return True` made `return False`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
