---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
digest: cd321c574692fe6db7ebcfb7373ec3fadf6aa384b0e73f35354db90536f5a84b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
```

## Break

`participant_asks` is taken out of the families whose gone copies the apply deletes, so a participant's gone ask is no longer applied. (Refitted again at train 39, b00a9ee68: the list also holds the company personas since 7.531.00; the break still takes participant_asks out of it.) (Refitted at train 47's (A), 688a5a0a4: GONE_APPLIED gained DOCSHARES and PROJECTS; 'participant_asks' is taken out of it as before (reflowed so the statement's first line changes).) In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3725,9 +3725,8 @@
 #: and every copy in a persona's avatar folder stamped as the project's (``project-id``), each recorded; one
 #: unstamped or another project's is kept, as the deployment keeps it. The deployment removes them after the row,
 #: best effort (before, for a project's delete), so a source object left there is no reason to keep a copy.
-GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
-                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY,
-                                 DOCSHARES, PROJECTS})
+GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs', 'feedback_forms',
+                                 'library', PERSONA_LIBRARY, DOCSHARES, PROJECTS})
 #: A live project's voc-projects rows a child's own route deletes, by kind (``_project_row``): its documents (the
 #: document route's own prefixes), personas and product documents; an unmanaged document's revisions; a comment
 #: thread, and the series' pointer a revoke deletes.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:242: in test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of set object at 0xe45aa107aa40>({'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'})
E    +    where <built-in method isdisjoint of set object at 0xe45aa107aa40> = {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'}.isdisjoint
E    +    and   {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'} = _index(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe45aa12214e0>, meta=<function store_fo...adar'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks')}, participants=dynamodb.Table(name='voc-participants')))
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
========================= 1 failed, 1 warning in 1.25s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Without the person's copy, the mirror was all of their partition in default: its index row goes too. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.502.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
