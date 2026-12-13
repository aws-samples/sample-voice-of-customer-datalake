---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if pk.startswith(head) and shape.fullmatch(row_id):` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -545,7 +545,7 @@
     pk = str(item['pk'])
     for head, shape, id_field in AGENT_REGISTRY_HEADS:
         row_id = pk.removeprefix(head)
-        if pk.startswith(head) and shape.fullmatch(row_id):
+        if False:  # voc-eval3 break
             key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
             return {**_listing_row(key, item, at), id_field: row_id, 'created_at': at}
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:158: in test_default_s_hard_delete_reaches_every_copied_row
E   AssertionError: assert {'WS#ws_01M9Q...0123456789ab'} <= {'WS#ws_01M9Q...ENT_REGISTRY'}
E     
E     Extra items in the left set:
E     'WS#ws_01M9QMCC4M4JYQCE4PQAKT91VB#AGENT#ag_0123456789ab'
E     'WS#ws_01M9QMCC4M4JYQCE4PQAKT91VB#AGENT#ag_0123456789ac'
E     'WS#ws_01M9QMCC4M4JYQCE4PQAKT91VB#WORKFLOW#wf_0123456789ab'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_default_s_hard_delete_reaches_every_copied_row
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

jobs/workspace_delete/sweeps.py: the agents' owner list reads ``WS#{d}#AGENT_REGISTRY`` and deletes each partition it names whole, then the registry: every copy is in one of them. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
