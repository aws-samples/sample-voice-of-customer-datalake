---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_row_of_neither_form_is_refused_by_the_rule_itself
digest: 01f75b9bbf432e4e7df7b63d31f37aabd092bbac614b5568c162ef7df3bd5727
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r1, the agents' runs copied into default (the Mac's 19:43: M1's precondition 2 refused on them).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_row_of_neither_form_is_refused_by_the_rule_itself
```

## Break

In `voc-datalake/scripts/workspaces/migration_agent_runs.py`, `raise _refused(UNKNOWN_RUN_ROW)` became `return item  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
index 84e307a64..a947c43fe 100644
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -64,7 +64,7 @@ def runs_item(item: dict[str, Any]) -> dict[str, Any]:
         return _journal_row(item, pk, sk)
     if pk.startswith(AGENT_PREFIX) and sk.startswith(RUN_PREFIX):
         return _run_row(item, pk, sk)
-    raise _refused(UNKNOWN_RUN_ROW)
+    return item  # voc-eval3 break
 
 
 def _journal_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________ test_a_row_of_neither_form_is_refused_by_the_rule_itself ___________
voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:130: in test_a_row_of_neither_form_is_refused_by_the_rule_itself
    with pytest.raises(step.script.copier.ItemRefused) as refused:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ItemRefused

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_a_row_of_neither_form_is_refused_by_the_rule_itself
======================== 1 failed, 368 passed in 14.93s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py .        [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

M1's classify routes only a journal and a run's row to the family; the rule refuses anything else on its own, so it never relies on that routing (``unknown_run_row``). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
