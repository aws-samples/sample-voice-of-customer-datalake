---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_without_the_secret_the_id_is_not_rebuilt_from_public_values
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_without_the_secret_the_id_is_not_rebuilt_from_public_values
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `digest = hmac.new(secret, f'{request_id}\x1f{old_support_id}'.encode(), hashlib.sha256).hexdigest()` became `digest = hashlib.sha256(f'{request_id}\x1f{old_support_id}'.encode()).hexdigest()  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -343,7 +343,7 @@
     the same key (scripts/workspaces/migration_feature_boards.py); two +1s of one person on one request (an old random
     id beside an address-derived one) get two ids. The old id may derive from the address (``support_id_for``); keyed
     by the secret, the new one discloses nothing of it."""
-    digest = hmac.new(secret, f'{request_id}\x1f{old_support_id}'.encode(), hashlib.sha256).hexdigest()
+    digest = hashlib.sha256(f'{request_id}\x1f{old_support_id}'.encode()).hexdigest()  # voc-eval3 break
     return f'{SUPPORT_PREFIX}_{digest[:ID_HEX_BYTES * 2]}'
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_without_the_secret_the_id_is_not_rebuilt_from_public_values _______
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:150: in test_without_the_secret_the_id_is_not_rebuilt_from_public_values
    assert new_id not in guesses
E   AssertionError: assert '85ed01d183b84fa5' not in {'033e6363de362cd4', '0ec2878f45db7cdc', '1023c025fd53e638', '15859a07e43b5b94', '17114ec1ddc8d7ea', '1f4900158c67eb24', ...}

FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_without_the_secret_the_id_is_not_rebuilt_from_public_values
======================= 12 failed, 205 passed in 36.69s ========================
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

============================== 1 passed in 0.10s ===============================
```

## Reasons

What a board viewer can know of an erasure (the request's id, the +1's time, ``deidentified_at``; the job's id, ``er_`` + its start in milliseconds, guessable from that time; the old id, which they may compute from an address they know) rebuilds no new id: neither a plain digest of them nor an HMAC keyed by any of them, the secret aside. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
