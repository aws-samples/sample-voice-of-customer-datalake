---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed
digest: 039f2393b2cb5103be394033ce390dce558c5dbaba34f12455daf092573f3146
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 688a5a0a4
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

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed
```

## Break

`participant_asks` is taken out of the families whose gone copies the apply deletes, so a participant's gone ask is no longer applied. (Refitted again at train 39, b00a9ee68: the list also holds the company personas since 7.531.00; the break still takes participant_asks out of it.) (Refitted at train 47's (A), 688a5a0a4: GONE_APPLIED gained DOCSHARES and PROJECTS; 'participant_asks' is taken out of it as before (reflowed so the statement's first line changes).) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3466,3 +3466,2 @@
-GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
-                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY,
-                                 DOCSHARES, PROJECTS})
+GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs', 'feedback_forms',
+                                 'library', PERSONA_LIBRARY, DOCSHARES, PROJECTS})
```

## Red

```
_ test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:253: in test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed
    assert report.get('deleted') == {'participant_asks': 2}
E   AssertionError: assert None == {'participant_asks': 2}
E    +  where None = <built-in method get of dict object at 0xfcd8dcb5d800>('deleted')
E    +    where <built-in method get of dict object at 0xfcd8dcb5d800> = {'status': 'refused', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-11T12:00:00.866013+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_delete_ask_cut_short_has_its_gone_rows_copies_deleted_and_the_ask_kept_listed
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

``delete_ask`` deletes the recipients' rows and mirrors before the META: one cut short leaves the META. Those two copies go, each with its tombstone; the ask's META and its partition's index row stay. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.502.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
