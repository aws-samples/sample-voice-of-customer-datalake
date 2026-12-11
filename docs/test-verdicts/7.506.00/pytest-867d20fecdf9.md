---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
digest: 2fac65250fd0886bc599d7794bb9607f1f99bba634602b556ce1628de321b0d0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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

3h, the feedback boards' workspace form, B4b (voc-mp-g's design, ~/reports/voc-mp-g-b4b-design.md; on 7.494.00): a workspace's own erasure by email walks its boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `if walk.run.get('workspace_id'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1002,7 +1002,7 @@
     job by its Scan (every place's rows), a job that names a workspace by that workspace's listing alone (7.506.00)."""
     table, value = walk.tables[boards.STORE_BOARDS], str(walk.event.get('value') or '')
     eraser = boards.BoardEraser(walk.run, walk.tables, walk.s3, RAW_DATA_BUCKET, value, _migration_copy(walk))
-    if walk.run.get('workspace_id'):
+    if False:  # voc-eval3 break
         place = _named_scope(walk)
         return _erase_pages(walk, PHASE_BOARDS, cursor, lambda at: boards.workspace_page(table, place, value, at),
                             eraser.tombstones, eraser.erase, boards.listing_position)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:88: in test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:60: in _erase
voc-datalake/lambda/jobs/retention/handler.py:1403: in handle_event
voc-datalake/lambda/jobs/retention/handler.py:1449: in _invocation
voc-datalake/lambda/jobs/retention/handler.py:1546: in _run
voc-datalake/lambda/jobs/retention/handler.py:1336: in _walk_phases
voc-datalake/lambda/jobs/retention/handler.py:1009: in _erase_from_boards
voc-datalake/lambda/jobs/retention/handler.py:789: in _erase_pages
voc-datalake/lambda/jobs/retention/handler.py:730: in _walk
E   AssertionError: a workspace job read a Scan
FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.506.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
