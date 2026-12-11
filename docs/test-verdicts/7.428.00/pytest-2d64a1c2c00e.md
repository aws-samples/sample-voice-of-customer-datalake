---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_every_row_moves_under_defaults_prefix_with_its_listing_index
digest: 48c260e968869a376605b10f7963d447b47e07d020fa47311b78f13bfe515405
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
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

3h-M2's copy of the deployment's agents and workflows into default (their runs stay a blocker until 3g3-r).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_every_row_moves_under_defaults_prefix_with_its_listing_index
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `AGENTS_STEP: ('voc-agents', ('agents',)),; if status not in TERMINAL_RUN_STATUSES:` became `AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break: the agents step takes the runs; if False:  # voc-eval3 break: and any status`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 08cf8b99d..812ded9e7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -978,7 +978,7 @@ COPY_STEPS: Final[Mapping[str, tuple[str, tuple[str, ...]]]] = {
     # REV# rows under default's prefix, their listing index's partition too; each partition registered first in
     # default's ``WS#{d}#AGENT_REGISTRY`` (migration_copy.py ``_agents_listing``), which default's hard delete and
     # export read. An agent turned on is copied off (``migration_enabled`` kept for 3g3-r); its runs are agent_runs'.
-    AGENTS_STEP: ('voc-agents', ('agents',)),
+    AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break: the agents step takes the runs
     # The agents' runs (3g3-r1, migration_agent_runs.py): each finished run's row in its agent's partition and its
     # journal under default's prefix; each journal registered first in default's ``WS#{d}#AGENT_REGISTRY``
     # (migration_copy.py ``_runs_listing``), which default's hard delete reads. A run still under way refuses the step.
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
index 84e307a64..49705ffda 100644
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -85,6 +85,6 @@ def _run_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
     status = item.get('status')
     if 'gsi1pk' in item or status in ACTIVE_RUN_STATUSES:
         raise _refused(ACTIVE_RUN)
-    if status not in TERMINAL_RUN_STATUSES:
+    if False:  # voc-eval3 break: and any status
         raise _refused(UNKNOWN_RUN_STATUS)
     return item
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_every_row_moves_under_defaults_prefix_with_its_listing_index _______
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:94: in test_every_row_moves_under_defaults_prefix_with_its_listing_index
    assert not sources & {(row['pk'], row['sk']) for row in LEFT}
E   AssertionError: assert not ({('AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'), ('AGENT#ag_0123456789ab', 'META'), ('AGEN...('AGENT#ag_0123456789ac', 'META'), ('WORKFLOW#wf_0123456789ab', 'CURRENT'), ('WORKFLOW#wf_0123456789ab', 'REV#000001')} & {('AGENT#ag_0123456789ab', 'RUN#ar_0123456789abcd'), ('AGENTSEED', 'v1'), ('PLAN#p1', 'META')})
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,578+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1YCDR9VV4ACVSJP4AS"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_every_row_moves_under_defaults_prefix_with_its_listing_index
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.74s ===============================
```

## Reasons

`test_every_row_moves_under_defaults_prefix_with_its_listing_index`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
