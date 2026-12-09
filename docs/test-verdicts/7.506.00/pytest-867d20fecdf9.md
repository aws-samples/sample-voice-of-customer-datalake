---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `if walk.run.get('workspace_id'):` became `if False:  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -981,7 +981,7 @@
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

The test file run on this break; its section, red at its own assertion:

```
_ test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address _
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:86: in test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
    _erase(aws, worker_context)
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:58: in _erase
    return handler.handle_event(_job(aws, 'email', value), context)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:1357: in handle_event
    return _invocation(tables, event, context, mode)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:1403: in _invocation
    return _run(tables, context, event, state)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:1500: in _run
    handed_over = _walk_phases(Walk(tables, context, event, state, filters, get_s3_client(),
voc-datalake/lambda/jobs/retention/handler.py:1297: in _walk_phases
    handed_over = _PHASE_RUNNERS[phase](walk, cursor)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:988: in _erase_from_boards
    return _erase_pages(walk, PHASE_BOARDS, cursor, lambda at: boards.scan_page(table, value, at),
voc-datalake/lambda/jobs/retention/handler.py:768: in _erase_pages
    return _walk(walk, phase, cursor, scan, handle)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:709: in _walk
    page = scan(cursor)
           ^^^^^^^^^^^^
voc-datalake/lambda/jobs/retention/handler.py:988: in <lambda>
    return _erase_pages(walk, PHASE_BOARDS, cursor, lambda at: boards.scan_page(table, value, at),
                                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1176: in __call__
    return self._mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1180: in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
    raise effect
E   AssertionError: a workspace job read a Scan

FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address
========================= 5 failed, 1 passed in 1.32s ==========================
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

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_it_leaves_the_deployments_and_another_workspaces_rows_of_the_same_address`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
