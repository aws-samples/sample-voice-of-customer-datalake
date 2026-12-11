---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
digest: 6b43226d7601ba67fb27a4d908bd955708b851589158845ea71d33f4a727559b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
```

## Break

In `voc-datalake/lambda/jobs/retention/boards_rekey.py`, `_DROPPED: Final = frozenset({'email', 'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})` became `_DROPPED: Final = frozenset({'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -57,7 +57,7 @@
 # What the re-keyed row drops: the person, and the old key / id it is replaced under. A copy's ``migrated_from``,
 # which names the old, email-derived key (``SUP#{sha256(request, email)}``), is not kept as read: it is rewritten to
 # the new key (``_copy_marker``); its time stays (the module docstring says why: migration_copy.py ``_ours``).
-_DROPPED: Final = frozenset({'email', 'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})
+_DROPPED: Final = frozenset({'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})  # voc-eval3 break
 
 
 def _copy_marker(row: Mapping[str, Any], request_id: str, support_id: str) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_the_rekeyed_support_keeps_its_values_without_the_person _________
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:58: in test_the_rekeyed_support_keeps_its_values_without_the_person
    assert 'email' not in row
E   AssertionError: assert 'email' not in {'request_id': 'fr_000000000001', 'email': 'account.manager@example.com', 'is_reporter': True, 'customer': 'Example Air', ...}
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
============================== 1 failed in 0.37s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

`test_the_rekeyed_support_keeps_its_values_without_the_person`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (11 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
