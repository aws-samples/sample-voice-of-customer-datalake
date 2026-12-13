---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_every_row_moves_under_defaults_prefix_with_its_listing_index
digest: c42fd2279ef095384036a095e90356295b112fdc1675991df66b33a18cf765ea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1608,7 +1608,7 @@
     # REV# rows under default's prefix, their listing index's partition too; each partition registered first in
     # default's ``WS#{d}#AGENT_REGISTRY`` (migration_copy.py ``_agents_listing``), which default's hard delete and
     # export read. An agent turned on is copied off (``migration_enabled`` kept for 3g3-r); its runs are agent_runs'.
-    AGENTS_STEP: ('voc-agents', ('agents',)),
+    AGENTS_STEP: ('voc-agents', ('agents', 'agent_runs')),  # voc-eval3 break: the agents step takes the runs
     # The agents' runs (3g3-r1, migration_agent_runs.py): each finished run's row in its agent's partition and its
     # journal under default's prefix; each journal registered first in default's ``WS#{d}#AGENT_REGISTRY``
     # (migration_copy.py ``_runs_listing``), which default's hard delete reads. A run still under way refuses the step.
diff --git a/voc-datalake/scripts/workspaces/migration_agent_runs.py b/voc-datalake/scripts/workspaces/migration_agent_runs.py
--- a/voc-datalake/scripts/workspaces/migration_agent_runs.py
+++ b/voc-datalake/scripts/workspaces/migration_agent_runs.py
@@ -85,6 +85,6 @@
     status = item.get('status')
     if 'gsi1pk' in item or status in ACTIVE_RUN_STATUSES:
         raise _refused(ACTIVE_RUN)
-    if status not in TERMINAL_RUN_STATUSES:
+    if False:  # voc-eval3 break: and any status
         raise _refused(UNKNOWN_RUN_STATUS)
     return item
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:94: in test_every_row_moves_under_defaults_prefix_with_its_listing_index
E   AssertionError: assert not ({('AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'), ('AGENT#ag_0123456789ab', 'META'), ('AGEN...('AGENT#ag_0123456789ac', 'META'), ('WORKFLOW#wf_0123456789ab', 'CURRENT'), ('WORKFLOW#wf_0123456789ab', 'REV#000001')} & {('AGENT#ag_0123456789ab', 'RUN#ar_0123456789abcd'), ('AGENTSEED', 'v1'), ('PLAN#p1', 'META')})
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_every_row_moves_under_defaults_prefix_with_its_listing_index
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `migrate_copy.py` and `migration_agent_runs.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_every_row_moves_under_defaults_prefix_with_its_listing_index`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
