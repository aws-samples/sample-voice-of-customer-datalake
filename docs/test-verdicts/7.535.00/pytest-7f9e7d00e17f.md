---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_without_the_secret_the_id_is_not_rebuilt_from_public_values
digest: 6b43226d7601ba67fb27a4d908bd955708b851589158845ea71d33f4a727559b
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py F            [100%]
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:150: in test_without_the_secret_the_id_is_not_rebuilt_from_public_values
E   AssertionError: assert '85ed01d183b84fa5' not in {'033e6363de362cd4', '0ec2878f45db7cdc', '1023c025fd53e638', '15859a07e43b5b94', '17114ec1ddc8d7ea', '1f4900158c67eb24', ...}
FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_without_the_secret_the_id_is_not_rebuilt_from_public_values
========================= 1 failed, 1 warning in 0.16s =========================
```

## Green

After `feature_requests_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]
========================= 1 passed, 1 warning in 0.11s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]
========================= 1 passed, 1 warning in 0.12s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What a board viewer can know of an erasure (the request's id, the +1's time, ``deidentified_at``; the job's id, ``er_`` + its start in milliseconds, guessable from that time; the old id, which they may compute from an address they know) rebuilds no new id: neither a plain digest of them nor an HMAC keyed by any of them, the secret aside. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (12 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.535.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
