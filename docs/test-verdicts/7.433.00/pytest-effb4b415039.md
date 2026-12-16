---
item: 7.433.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
digest: 9ebbdf4f204f0241e9abea15a256593e6e7d0ceb905f20b25edd1d6c21f0f394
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
```

## Break

(Refitted to the code as it is now, the same rule: STEPPED gained B5's feedback boards after agent_runs; the break still leaves agent_runs unstepped.) In `voc-datalake/scripts/workspaces/migration_families.py`, `('voc-agents', 'agent_runs')})` became `})  # voc-eval3 break: agent_runs unstepped`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 7962493ec..b082b172e 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -372,7 +372,7 @@
     ('voc-agents', 'agents'),
     # the agents' runs (3g3-r1): each run's row and journal, each journal registered in default's AGENT_REGISTRY
     # before its rows, so default's hard delete reaches it
-    ('voc-agents', 'agent_runs'),
+# voc-eval3 break: agent_runs unstepped
     # B5: the feedback boards (each board and request in default's own listing, which default's hard delete and the
     # erasure by email read; default's board audience rebuilt after the walk from the copies, each read by key)
     ('voc-feature-requests', 'feedback_boards')})
```

## Red

```
____ test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:2263: in test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
    assert forms.passed, forms.detail
E   AssertionError: rows of families with no workspace form or no M2 step yet: agent_runs (1 rows, 1 may hold a person's data)
E   assert False
E    +  where False = Check(precondition=2, name='families_have_workspace_forms', passed=False, detail="rows of families with no workspace form or no M2 step yet: agent_runs (1 rows, 1 may hold a person's data)").passed
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

A run queued and never started has its row in its agent's partition and no RUN# partition at all: since 3g3-r1 the family moves with its step (``agent-runs``), so its rows no longer refuse precondition 2's forms (the declared ``family_forms`` still names the agents' runs until 3g3-r2 lets a run start in default). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.433.00, taken for voc-eval3/1 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
