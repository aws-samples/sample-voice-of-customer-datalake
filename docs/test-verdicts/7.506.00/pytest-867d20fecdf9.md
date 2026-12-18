---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
digest: 711dac1cbc750c7156e5deec1566cc1a294cd223190b68222a5b45bfdcc1fcf7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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

A workspace's board erasure walks the deployment's place instead of its own (`place = _named_scope(walk)` became `place = None`).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1049,7 +1049,7 @@
     table, value = walk.tables[boards.STORE_BOARDS], str(walk.event.get('value') or '')
     eraser = boards.BoardEraser(walk.run, walk.tables, walk.s3, RAW_DATA_BUCKET, value, _migration_copy(walk))
     if walk.run.get('workspace_id'):
-        place = _named_scope(walk)
+        place = None  # voc-eval break
         return _erase_pages(walk, PHASE_BOARDS, cursor, lambda at: boards.workspace_page(table, place, value, at),
                             eraser.tombstones, eraser.erase, boards.listing_position)
     return _erase_pages(walk, PHASE_BOARDS, cursor, lambda at: boards.scan_page(table, value, at),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:93: in test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
E   AssertionError: assert (None, None) == ('rhea@exampl...', 'Reporter')
E     
E     At index 0 diff: None != 'rhea@example.com'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

`test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.506.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict's Break (the workspace branch skipped) now stops at the conftest's Scan guard before this test's own check, so it is re-recorded on this one, of the same rule.
