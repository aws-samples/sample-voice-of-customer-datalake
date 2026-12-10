---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_erased_support_id_is_keyed_by_the_jobs_secret
digest: d44e8cc652408f1c89cb72de356187165c83aca5650cb8b9953d6152b4bf6850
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_erased_support_id_is_keyed_by_the_jobs_secret
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `digest = hmac.new(secret, f'{request_id}\x1f{old_support_id}'.encode(), hashlib.sha256).hexdigest()` became `digest = hmac.new(secret, f'{request_id}'.encode(), hashlib.sha256).hexdigest()  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -343,7 +343,7 @@
     the same key (scripts/workspaces/migration_feature_boards.py); two +1s of one person on one request (an old random
     id beside an address-derived one) get two ids. The old id may derive from the address (``support_id_for``); keyed
     by the secret, the new one discloses nothing of it."""
-    digest = hmac.new(secret, f'{request_id}\x1f{old_support_id}'.encode(), hashlib.sha256).hexdigest()
+    digest = hmac.new(secret, f'{request_id}'.encode(), hashlib.sha256).hexdigest()  # voc-eval3 break
     return f'{SUPPORT_PREFIX}_{digest[:ID_HEX_BYTES * 2]}'
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____________ test_the_erased_support_id_is_keyed_by_the_jobs_secret ____________
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:119: in test_the_erased_support_id_is_keyed_by_the_jobs_secret
    assert new_id == 'sup_' + hmac.new(SECRET, f'{REQUEST}\x1f{old_id}'.encode(), hashlib.sha256).hexdigest()[:16]
E   AssertionError: assert 'sup_225c1e7a6136b4b3' == 'sup_aa6da425e3345b19'
E     
E     - sup_aa6da425e3345b19
E     + sup_225c1e7a6136b4b3

FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_erased_support_id_is_keyed_by_the_jobs_secret
======================= 11 failed, 206 passed in 35.50s ========================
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

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.09s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.10s ===============================
```

## Reasons

``erased_support_id``: ``sup_`` + the first 16 hex of HMAC-SHA256(key = the job's secret, request id, unit separator, old id), a support id as the store shapes one (``is_id``); the same for one job's secret, request and old id (the deployment's +1 and default's copy share all three), another for another request, another old id (two +1s of one person on one request) or another job (another secret), and nothing of the address: no part of its digests, nor of the old id. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (11 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
