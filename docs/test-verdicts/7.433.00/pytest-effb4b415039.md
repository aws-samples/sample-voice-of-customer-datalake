---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
digest: 99d2f9e6ccfc7e5cfa10d5c6bfa60d9b6710b8d6b8ae324e6ce4cf4483e1e3a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `('voc-agents', 'agent_runs')})` became `})  # voc-eval3 break: agent_runs unstepped`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..695990e45 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -324,7 +324,7 @@ STEPPED: Final = frozenset({
     ('voc-agents', 'agents'),
     # the agents' runs (3g3-r1): each run's row and journal, each journal registered in default's AGENT_REGISTRY
     # before its rows, so default's hard delete reaches it
-    ('voc-agents', 'agent_runs')})
+    })  # voc-eval3 break: agent_runs unstepped
 #: A family the design moves without an M2 copy: the MCP tokens keep their rows, M3 setting their ``workspace`` to
 #: default's id at the mark (docs/multi-workspace.md, "MCP tokens and grants"; M1 counts them, ``tokens_and_grants``).
 MOVED_IN_PLACE: Final = frozenset({'mcp_tokens'})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it _____
voc-datalake/lambda/shared/test/test_migrate_default_script.py:2216: in test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
    assert forms.passed, forms.detail
E   AssertionError: rows of families with no workspace form or no M2 step yet: agent_runs (1 rows, 1 may hold a person's data)
E   assert False
E    +  where False = Check(precondition=2, name='families_have_workspace_forms', passed=False, detail="rows of families with no workspace form or no M2 step yet: agent_runs (1 rows, 1 may hold a person's data)").passed

FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
======================== 3 failed, 366 passed in 16.10s ========================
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

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

A run queued and never started has its row in its agent's partition and no RUN# partition at all: since 3g3-r1 the family moves with its step (``agent-runs``), so its rows no longer refuse precondition 2's forms (the declared ``family_forms`` still names the agents' runs until 3g3-r2 lets a run start in default). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
