---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
digest: 47701b5aa62df4182e0ea50eee22106d0fed04db7adc75f25cd0afcb43b4ec19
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

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `if claim_of(project) != ws:` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
index 903086316..a87a103ac 100644
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -94,5 +94,5 @@
     projects = {str(row['project_id']) for row in by_family.get(FAMILY, ())
                 if str(row.get('sk', '')).startswith(ROW_SK_PREFIX) and isinstance(row.get('project_id'), str)}
     for project in sorted(projects):
-        if claim_of(project) != ws:
+        if False:  # voc-eval3 break
             raise Refused(ROW_PROJECT_MISSING)
```

## Red

```
__________ test_the_real_store_reads_the_claim_the_projects_step_puts __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py:193: in test_the_real_store_reads_the_claim_the_projects_step_puts
    assert (refused['status'], refused.get('reason')) == ('refused', 'row_project_missing'), refused
E   AssertionError: {'status': 'ready', 'step': 'board', 'applied': True, 'checked_at': '2026-12-16T12:00:01.152540+00:00', ...}
E   assert ('ready', None) == ('refused', '...ject_missing')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
============================== 1 failed in 1.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_real_store_reads_the_claim_the_projects_step_puts
============================== 1 passed in 2.17s ===============================
```

```
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 2.17s ===============================
```

## Reasons

No stub: migrate_copy.py's store over moto with voc-projects named, as a deployment holding projects has it (no projects table in the environment, as in the operator's shell). With no claim the step refuses; once the store's own ``put_claim`` (the projects step's) claims the board's project for default, it copies. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
