---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_every_page_of_the_workspaces_listing_is_walked
digest: b14c281aad92088ebfa13a5a54df01bd5a17281edee2fbb8fdd9af1a4ef98e7c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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
@@ -178,7 +178,8 @@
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

The test file run on this break; its section, red at its own assertion:

```
_____________ test_every_page_of_the_workspaces_listing_is_walked ______________
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:106: in test_every_page_of_the_workspaces_listing_is_walked
    assert 'reporter_email' not in table.get_item(Key=request_key(request_id, workspace=here))['Item']
E   AssertionError: assert 'reporter_email' not in {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000c1', 'sk': 'META', 'request_id': 'fr_00000000000000c1', 'board_id': 'brd_sales', ...}

FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_every_page_of_the_workspaces_listing_is_walked
========================= 2 failed, 4 passed in 1.34s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

`test_every_page_of_the_workspaces_listing_is_walked`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
