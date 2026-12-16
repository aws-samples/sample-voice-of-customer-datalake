---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice
digest: 629990e12bdb8f4ce4b02474bf15fc5029db553442b9fbe38420a16ed562be5a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice
```

## Break

(Refitted to the code as it is now, the same rule: A paused agent copied off keeps only who paused it in migration_paused, not when, so 3g3-r can no longer restore the pause as it was.) In `voc-datalake/scripts/workspaces/migration_agents.py`, `copied[MIGRATION_PAUSED] = {'at': item.get('paused_at'), 'by': item.get('paused_by')}` became `pass  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_agents.py b/voc-datalake/scripts/workspaces/migration_agents.py
--- a/voc-datalake/scripts/workspaces/migration_agents.py
+++ b/voc-datalake/scripts/workspaces/migration_agents.py
@@ -124,7 +124,7 @@
     copied.update({'enabled': False, MIGRATION_ENABLED: True})
     if item.get('paused') is True:
         copied['paused'] = False
-        copied[MIGRATION_PAUSED] = {'at': item.get('paused_at'), 'by': item.get('paused_by')}
+        copied[MIGRATION_PAUSED] = {'by': item.get('paused_by')}  # voc-eval3 break
     return copied
 
 
```

## Red

```
____ test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:120: in test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice
    assert meta['migration_paused'] == {'at': '2026-12-02T09:00:00+00:00', 'by': 'ada'}
E   AssertionError: assert {'by': 'ada'} == {'at': '2026-..., 'by': 'ada'}
E     
E     Omitting 1 identical items, use -vv to show
E     Right contains 1 more item:
E     {'at': '2026-12-02T09:00:00+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_a_paused_agent_copied_off_ends_its_pause_kept_for_the_runs_slice
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

## Reasons

A paused agent is always an enabled one (shared/agents_store.py): copied off, its pause ends too, kept in ``migration_paused``; the copy writes no history row for it. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
