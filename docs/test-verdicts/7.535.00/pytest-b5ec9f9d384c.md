---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `run[retention.REKEY_KEY_FIELD] = job.get(retention.REKEY_KEY_FIELD)` became `run[retention.REKEY_KEY_FIELD] = bytes(32).hex()  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -517,7 +517,7 @@
     # The job's own secret, read back from its row at every claim (runs.py ``claim_erasure_job``: set once): the key of
     # each re-keyed +1's new id (boards.py ``erasure_key_id``). In this invocation's memory only: no hand-over event,
     # audit row or answer carries it.
-    run[retention.REKEY_KEY_FIELD] = job.get(retention.REKEY_KEY_FIELD)
+    run[retention.REKEY_KEY_FIELD] = bytes(32).hex()  # voc-eval3 break
     if job.get('value_hash') != sha256_hex(value):
         raise ValueError('The erasure value does not match the job')
     scope = _named_workspace(job, workspaces, aggregates_table)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_two_supports_of_one_address_on_one_request_get_two_keys _________
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:228: in test_two_supports_of_one_address_on_one_request_get_two_keys
    assert ids == sorted([_keyed(secret, derived), _keyed(secret, legacy)])
E   AssertionError: assert ['sup_2355808...98c13de96517'] == ['sup_76153c5...fe704c450a51']
E     
E     At index 0 diff: 'sup_2355808e7980df27' != 'sup_76153c52aeee1aee'
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_two_supports_of_one_address_on_one_request_get_two_keys
======================== 2 failed, 215 passed in 37.29s ========================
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

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

An old random-id +1 beside the address-derived one, both of the erased address, on one request: their old ids differ, so one job re-keys them to two ids, each with its own tombstone; no collision, no ``SupportKeptChanging``, the job completes and no row keeps the address. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
