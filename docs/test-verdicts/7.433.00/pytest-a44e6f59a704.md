---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
digest: e3067f72d4e3e614f06704e8dd48bffae181a11f6b814a2b30005f37625b1205
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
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

3g3-r1, the agents' runs copied into default (the Mac's 19:43: M1's precondition 2 refused on them).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
```

## Break

(Refitted to the code as it is now, the same rule: A journal's registry row in default's AGENT_REGISTRY is still put at RUN#{run} but names no run (its run_id is the partition head RUN#{run}, not the run's id), so default's hard delete cannot build the journal's partition from it.) In `voc-datalake/scripts/workspaces/migration_copy.py`, `if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):` became `if False:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index 50eef7361..02fa4a4a9 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -565,7 +565,7 @@
     run_id = pk.removeprefix(RUN_JOURNAL_HEAD)
     if pk.startswith(RUN_JOURNAL_HEAD) and RUN_ID_RE.fullmatch(run_id):
         key = {'pk': agent_registry_pk(WorkspaceScope(ws)), 'sk': pk}
-        return {**_listing_row(key, item, at), 'run_id': run_id, 'created_at': at}
+        return {**_listing_row(key, item, at), 'run_id': pk, 'created_at': at}  # voc-eval3 break
     return _agents_listing(item, ws, at)
 
 
```

## Red

```
________ test_each_journal_is_registered_where_defaults_delete_finds_it ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py:84: in test_each_journal_is_registered_where_defaults_delete_finds_it
    assert registry[f'RUN#{RUN}']['run_id'] == RUN
E   AssertionError: assert 'RUN#ar_0123456789abcd' == 'ar_0123456789abcd'
E     
E     - ar_0123456789abcd
E     + RUN#ar_0123456789abcd
E     ? ++++
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
============================== 1 failed in 1.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_agent_runs.py::test_each_journal_is_registered_where_defaults_delete_finds_it
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

Default's hard delete reaches a run's journal only through its ``RUN#{run}`` registry row (sweeps.py ``_AGENT_REGISTRY_KINDS``): the copy puts it, and the delete's own builder makes the copied journal's partition from it; the run's own row is reached through its agent's registry row. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
