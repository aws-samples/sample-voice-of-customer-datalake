---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_one_job_rekeys_every_places_support_of_the_request_to_one_key
digest: d27ecfa256cf0e4c6df979e6058b3079c9ec24e31c6e8d8fbd22e78c2fe98717
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_one_job_rekeys_every_places_support_of_the_request_to_one_key
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `return {**tombstone_record(run, BOARDS_SOURCE, new_support_id, STORE_BOARDS, now, retention.item_scope(row),` became `return {**tombstone_record(run, BOARDS_SOURCE, new_support_id, STORE_BOARDS, now, None,  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -296,7 +296,7 @@
     if not new_support_id:
         raise ValueError('a +1 tombstone names the re-keyed support id')
     # Its place in its key and its ``workspace_id`` both from ``tombstone_record`` (the row's scope).
-    return {**tombstone_record(run, BOARDS_SOURCE, new_support_id, STORE_BOARDS, now, retention.item_scope(row),
+    return {**tombstone_record(run, BOARDS_SOURCE, new_support_id, STORE_BOARDS, now, None,  # voc-eval3 break
                                action='deidentified'),
             'feature_request_id': request_id, 'support_id': new_support_id}
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ test_one_job_rekeys_every_places_support_of_the_request_to_one_key ______
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:130: in test_one_job_rekeys_every_places_support_of_the_request_to_one_key
    assert sorted((row['job_id'], row.get('workspace_id', '')) for row in tombstones) == [(JOB_ID, ''), (JOB_ID, WS)]
E   AssertionError: assert [('er_00000000c0de', '')] == [('er_0000000...2Y4A5B6C7D8')]
E     
E     Right contains one more item: ('er_00000000c0de', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_one_job_rekeys_every_places_support_of_the_request_to_one_key
======================== 1 failed, 216 passed in 34.88s ========================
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

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

B5, the shared key (M3's delta meets default's copy at the deployment's key): the deployment's +1 and a workspace's of the same address and request (one old id), re-keyed by one job, get ONE id: ``sup_`` + the first 16 hex of HMAC-SHA256 under the job row's own secret over the request's id and the old id, and nothing of the person: not the address, not the old, address-derived id. Each place keeps its own row and its own tombstone. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
