---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_every_page_of_the_workspaces_listing_is_walked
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_every_page_of_the_workspaces_listing_is_walked
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `listing = table.query(**listing_kwargs)` became `listing = {**table.query(**listing_kwargs), 'LastEvaluatedKey': None}  # voc-eval3 break; listing.pop('LastEvaluatedKey')`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -183,7 +183,8 @@
         'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names}
     if cursor:
         listing_kwargs['ExclusiveStartKey'] = dict(cursor)
-    listing = table.query(**listing_kwargs)
+    listing = {**table.query(**listing_kwargs), 'LastEvaluatedKey': None}  # voc-eval3 break
+    listing.pop('LastEvaluatedKey')
     own = request_pk('', workspace=workspace)
     items: list[dict[str, Any]] = []
     scanned = int(listing.get('ScannedCount', 0))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:108: in test_every_page_of_the_workspaces_listing_is_walked
E   AssertionError: assert 'reporter_email' not in {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000c1', 'sk': 'META', 'request_id': 'fr_00000000000000c1', 'board_id': 'brd_sales', ...}
FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_every_page_of_the_workspaces_listing_is_walked
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

## Reasons

`test_every_page_of_the_workspaces_listing_is_walked`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 44's freeze (3fe4e1720): train 44's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
